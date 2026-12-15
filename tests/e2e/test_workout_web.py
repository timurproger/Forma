import os
import re
import socket
import subprocess
import sys
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
import httpx
import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import expect, sync_playwright
from sqlalchemy.exc import SQLAlchemyError

from tests.integration.conftest import (
    ROOT,
    TEST_URL_VAR,
    backend_environment,
    migrate_test_database,
)

DEFAULT_E2E_DATABASE_URL = (
    "postgresql+asyncpg://forma_e2e:forma_e2e@127.0.0.1:55434/forma_test"
)


class ExpoFiles(SimpleHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path in {
            "/",
            "/login",
            "/workouts",
            "/workouts/new",
            "/workout",
        }:
            self.path = "/index.html"
        super().do_GET()


def wait_for_api(process, origin, log_file):
    for _ in range(100):
        if process.poll() is not None:
            break
        try:
            if httpx.get(f"{origin}/health", timeout=1).status_code == 200:
                return
        except httpx.RequestError:
            pass
        time.sleep(0.1)
    pytest.fail(f"FastAPI did not start:\n{log_file.read_text()}")


@pytest.fixture
def app_origins(tmp_path):
    database_url = os.environ.get(TEST_URL_VAR, DEFAULT_E2E_DATABASE_URL)
    try:
        database = migrate_test_database(database_url, create_if_missing=False)
    except ValueError as error:
        raise pytest.fail.Exception(str(error), pytrace=False) from None
    except (asyncpg.PostgresError, OSError, SQLAlchemyError, RuntimeError) as error:
        raise pytest.fail.Exception(
            f"Cannot use the local PostgreSQL 15 database forma_test "
            f"({type(error).__name__}). Start the test database as described in "
            f"README.md (default port 55434), or set {TEST_URL_VAR} to an "
            "existing local forma_test database.",
            pytrace=False,
        ) from None

    with socket.socket() as port:
        port.bind(("127.0.0.1", 0))
        api_port = port.getsockname()[1]
    api_origin = f"http://127.0.0.1:{api_port}"
    export_dir = tmp_path / "web"
    subprocess.run(
        [
            "npm",
            "--prefix",
            "frontend",
            "run",
            "build:web",
            "--",
            "--output-dir",
            str(export_dir),
        ],
        cwd=ROOT,
        env=os.environ | {"EXPO_PUBLIC_API_URL": api_origin},
        check=True,
        timeout=180,
    )

    handler = partial(ExpoFiles, directory=export_dir)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as web:
        web_origin = f"http://127.0.0.1:{web.server_port}"
        serve = Thread(target=web.serve_forever)
        serve.start()
        log_file = tmp_path / "uvicorn.log"
        try:
            with log_file.open("w") as log:
                process = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        "backend.main:app",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        str(api_port),
                    ],
                    cwd=ROOT,
                    env=os.environ
                    | backend_environment(database)
                    | {
                        "CORS_ORIGINS": f'["{web_origin}"]',
                    },
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                try:
                    wait_for_api(process, api_origin, log_file)
                    yield web_origin, api_origin
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        finally:
            web.shutdown()
            serve.join()


def test_create_workout_and_reopen_saved_set(app_origins):
    web_origin, api_origin = app_origins
    suffix = uuid4().hex[:12]
    credentials = {
        "email": f"e2e-{suffix}@example.com",
        "password": uuid4().hex,
    }
    workout = f"E2E Workout {suffix}"
    exercise = f"E2E Exercise {suffix}"

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(
                executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE"),
            )
        except PlaywrightError as error:
            if "executable doesn't exist" not in str(error).casefold():
                raise
            raise pytest.fail.Exception(
                "Playwright Chromium executable not found. Run "
                "'python -m playwright install chromium' using the project "
                "interpreter. If PLAYWRIGHT_CHROMIUM_EXECUTABLE is configured, "
                "check that it points to an existing executable.",
                pytrace=False,
            ) from None
        try:
            registration = httpx.post(
                f"{api_origin}/api/auth/register",
                json=credentials
                | {
                    "username": f"e2e-{suffix}",
                    "role": "student",
                    "level": "beginner",
                },
                timeout=10,
            )
            assert registration.status_code == 201
            page = browser.new_page(viewport={"width": 1360, "height": 940})
            page.goto(f"{web_origin}/login")
            page.get_by_label("Электронная почта", exact=True).fill(
                credentials["email"]
            )
            page.get_by_label("Пароль", exact=True).fill(credentials["password"])
            page.get_by_role("button", name="Войти", exact=True).click()
            page.wait_for_url(f"{web_origin}/")

            page.goto(f"{web_origin}/workouts/new")
            page.get_by_label("Название тренировки", exact=True).fill(workout)
            page.get_by_role("button", name="Сохранить тренировку").click()
            page.wait_for_url(re.compile(r"/workout\?"))
            detail_url = page.url

            page.get_by_role("button", name="Добавить упражнение").click()
            page.get_by_role("button", name="Создать своё упражнение").click()
            page.get_by_label("Название упражнения", exact=True).fill(exercise)
            page.get_by_label("Группа мышц", exact=True).fill("Спина")
            page.get_by_role("button", name="Создать", exact=True).click()
            expect(page.get_by_text(f"1. {exercise}", exact=True)).to_be_visible()

            page.get_by_label("Повторения", exact=True).first.fill("12")
            page.get_by_label("Вес (кг)", exact=True).first.fill("25")
            with page.expect_response(
                lambda response: (
                    response.url.startswith(f"{api_origin}/api/workouts/")
                    and response.url.endswith("/sets/")
                    and response.request.method == "POST"
                )
            ) as saved_set:
                page.get_by_role("button", name="Сохранить подход").first.click()
            assert saved_set.value.status == 201

            page.goto(f"{web_origin}/workouts?view=planned")
            page.get_by_role("link", name=f"Открыть: {workout}").click()
            page.wait_for_url(detail_url)
            expect(page.get_by_text(f"1. {exercise}", exact=True)).to_be_visible()
            expect(
                page.get_by_text(re.compile(r"12 повт\. · 25(?:\.00)? кг"))
            ).to_be_visible()
        finally:
            browser.close()

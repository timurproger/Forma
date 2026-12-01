from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from backend.app.services.calendar import fold_line, ics_text_escape
from backend.main import app


@pytest.fixture
def test_client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'forma.sqlite3'}")
    monkeypatch.setenv("APP_PASSWORD", "123-good-password-abc")
    monkeypatch.setenv("APP_SECRET", "some-randomly-generated-long-secret-for-tests")
    monkeypatch.setenv("PUBLIC_URL", "https://train.example.com")
    migrations = Config(str(Path(__file__).resolve().parents[1] / "backend" / "alembic.ini"))
    command.upgrade(migrations, "head")
    return TestClient(app, base_url="https://train.example.com"), migrations


def test_full_training_calendar_flow(test_client):
    tc, _ = test_client
    with tc as c:
        assert c.get("/api/me").json() == {"authenticated": False}
        assert c.get("/api/programs").status_code == 401
        assert c.post("/api/login", json={"password": "bad"}).status_code == 401
        assert c.post("/api/login", json={"password": "123-good-password-abc"}).status_code == 200
        program = {"name": "Дом — всё тело", "description": "Домашняя силовая", "location": "home", "color": "#ABF579", "exercises": [{"name": "Приседания", "sets": [{"reps": 12, "weight": 0, "rest": 60}, {"reps": 12, "weight": 8, "rest": 60}]}]}
        pid = c.post("/api/programs", json=program).json()["id"]
        programs = c.get("/api/programs").json()
        assert programs[0]["exercises"][0]["sets"][1]["weight"] == 8
        sid = c.post("/api/sessions", json={"program_id": pid, "start_utc": "2026-11-14T12:00:00Z", "duration_minutes": 90, "notes": "Вечер"}).json()["id"]
        session = c.get("/api/sessions").json()[0]
        assert session["id"] == sid
        assert session["logs"][0]["sets"][1]["reps"] == 12
        assert session["snapshot"]["location"] == "home"
        cfg = c.get("/api/settings").json()
        assert cfg["ics_url"].startswith("https://train.example.com/api/calendar/")
        feed = c.get(cfg["ics_url"].replace("https://train.example.com", ""))
        assert feed.status_code == 200
        assert "BEGIN:VEVENT" in feed.text
        assert "DTSTART:20261114T120000Z" in feed.text
        assert f"URL:https://train.example.com/?session={sid}" in feed.text
        assert "Дом — всё тело" in feed.text
        assert "\r\n" in feed.content.decode()
        assert all(len(x.encode("utf-8")) <= 75 for x in feed.content.decode().split('\r\n') if x)
        assert c.put(f"/api/sessions/{sid}",json={"status": "completed", "notes":"Всё отлично", "logs":[{"name":"Приседания","sets":[{"reps":14,"weight":0},{"reps":12,"weight":10}]}]}).status_code == 200
        updated = c.get("/api/sessions").json()[0]
        assert updated["status"] == "completed" and updated["logs"][0]["sets"][1]["weight"] == 10
        assert "✓" in c.get(cfg["ics_url"].replace("https://train.example.com", "")).text
        # Existing planned sessions persist even if the underlying template was deleted.
        assert c.delete(f"/api/programs/{pid}").status_code == 200
        assert c.get("/api/sessions").json()[0]["title"] == "Дом — всё тело"
        assert c.post("/api/calendar/rotate").status_code == 200
        assert c.get(cfg["ics_url"].replace("https://train.example.com", "")).status_code == 404
        assert c.delete(f"/api/sessions/{sid}").status_code == 200
        assert c.get("/api/sessions").json() == []
        assert c.post("/api/logout").status_code == 200
        assert c.get("/api/programs").status_code == 401


def test_input_validation_and_security(test_client):
    tc, _ = test_client
    with tc as c:
        c.post("/api/login",json={"password":"123-good-password-abc"})
        data={"name":"test","location":"gym","color":"#DEADBEEF","exercises":[{"name":"push-up","sets":[{"reps":0,"weight":-5}]}]}
        assert c.post("/api/programs",json=data).status_code==422
        assert c.post("/api/sessions",json={"program_id":999,"start_utc":"2026-11-14T09:00:00Z","duration_minutes":60}).status_code==404
        assert c.get("/api/calendar/wrong.ics").status_code==404
        assert c.post("/api/calendar/rotate",headers={"Origin":"https://evil.example"}).status_code==403
        assert c.get("/api/not-a-real-route").status_code==404
        assert c.get("/health").json()=={"status":"ok"}


def test_unicode_ical_escape():
    assert ics_text_escape('Привет, мир; 1\\2\nтест')=='Привет\\, мир\\; 1\\\\2\\nтест'
    line='SUMMARY:'+('Привет' * 100)
    folded=fold_line(line)
    assert all(len(part.encode('utf-8'))<=75 for part in folded.split('\r\n'))


def test_weekly_repeat_preserves_local_clock_across_dst(test_client):
    tc, _ = test_client
    with tc as c:
        c.post("/api/login", json={"password": "123-good-password-abc"})
        program = {"name": "Верх", "location": "gym", "color": "#ABF579", "exercises": [{"name": "Жим", "sets": [{"reps": 10, "weight": 40, "rest": 90}]}]}
        pid = c.post("/api/programs", json=program).json()["id"]
        r = c.post("/api/sessions", json={"program_id": pid, "start_utc": "2027-03-21T17:00:00Z", "duration_minutes": 60, "timezone_name": "Europe/Berlin", "repeat_weeks": 3})
        assert r.status_code == 201
        assert r.json()["count"] == 3
        rows = c.get("/api/sessions").json()
        assert [r["start_utc"] for r in rows] == ["2027-03-21T17:00:00Z", "2027-03-28T16:00:00Z", "2027-04-04T16:00:00Z"]
        first = rows[0]
        update = c.put(f"/api/sessions/{first['id']}", json={"status": "planned", "notes": "Перенёс занятие", "logs": first["logs"], "start_utc": "2027-03-21T15:00:00Z", "duration_minutes": 75})
        assert update.status_code == 200
        updated = c.get("/api/sessions").json()[0]
        assert updated["duration_minutes"] == 75 and updated["start_utc"] == "2027-03-21T15:00:00Z"


def test_completed_workout_can_be_added_directly(test_client):
    tc, _ = test_client
    with tc as c:
        assert c.post('/api/login', json={'password':'123-good-password-abc'}).status_code == 200
        program = {'name':'Верх дома', 'location':'home', 'color':'#ABF579',
                   'exercises':[{'name':'Отжимания','sets':[{'reps':15,'weight':0,'rest':60}]}]}
        pid = c.post('/api/programs', json=program).json()['id']
        data = {'program_id': pid, 'start_utc':'2026-11-02T10:00:00Z',
                'status': 'completed', 'duration_minutes':50, 'repeat_weeks':1}
        res = c.post('/api/sessions',json=data)
        assert res.status_code == 201, res.text
        record = c.get('/api/sessions').json()[0]
        assert record['status'] == 'completed'
        assert record['logs'][0]['sets'][0]['reps'] == 15
        assert record['program_id'] == pid
        cfg = c.get('/api/settings').json()
        feed = c.get(cfg['ics_url'].replace('https://train.example.com',''))
        assert '✓' in feed.text
        assert 'Верх дома' in feed.text
        assert c.post('/api/sessions', json={**data,'repeat_weeks':4}).status_code == 422
        assert len(c.get('/api/sessions').json()) == 1


def test_restart_and_repeated_upgrade_keep_data(test_client):
    tc, migrations = test_client
    with tc as c:
        c.post('/api/login', json={'password':'123-good-password-abc'})
        prog = {'name':'Ноги','location':'gym','color':'#ABF579',
                'exercises':[{'name':'Приседания','sets':[{'reps':10,'weight':40,'rest':90}]}]}
        pid = c.post('/api/programs',json=prog).json()['id']
        sid = c.post('/api/sessions',json={'program_id':pid,'start_utc':'2026-11-02T08:00:00Z'}).json()['id']
        calendar = c.get("/api/settings").json()["ics_url"]
    command.upgrade(migrations, "head")
    with tc as c:
        c.post('/api/login', json={'password':'123-good-password-abc'})
        assert c.get('/api/programs').json()[0]['id'] == pid
        assert c.get('/api/sessions').json()[0]['id'] == sid
        assert c.get("/api/settings").json()["ics_url"] == calendar

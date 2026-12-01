import hashlib
import hmac
import time

from fastapi import HTTPException, Request


def sign(expiry: int, secret: str):
    return hmac.new(secret.encode(), str(expiry).encode(), hashlib.sha256).hexdigest()


def token_valid(value: str, secret: str):
    try:
        exp_str, mac = value.split(".", 1)
        exp = int(exp_str)
        return exp > int(time.time()) and hmac.compare_digest(mac, sign(exp, secret))
    except (ValueError, AttributeError):
        return False


def require_user(request: Request):
    if not token_valid(request.cookies.get("forma_session", ""), request.app.state.secret):
        raise HTTPException(401, "Необходимо войти в приложение")
    return True


"""Register and log in with Supabase Auth (no extra packages needed)."""
import json
import os
import urllib.error
import urllib.request


def _env_paths():
    here = os.path.dirname(os.path.abspath(__file__))
    return [
        os.path.join(os.path.dirname(here), ".env"),
        os.path.join(here, ".env"),
        os.path.join(os.getcwd(), ".env"),
    ]


def _read_env():
    """Read KEY=value lines from the first .env file found."""
    values = {}
    path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        ".env"
    )
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return values

    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("utf-8-sig", errors="ignore")

    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")

    return values


_env = _read_env()
SUPABASE_URL = _env.get("SUPABASE_URL", "")
SUPABASE_KEY = (
    _env.get("SUPABASE_PUBLISHABLE_KEY")
    or _env.get("SUPABASE_KEY", "")
)


OFFLINE = "Can't reach the server. Check your internet connection and try again."

FRIENDLY = {
    "email_not_confirmed": "Please confirm your email first. Check your inbox and your spam folder.",
    "over_email_send_rate_limit": "Too many emails were sent. Please try again in a while.",
    "over_request_rate_limit": "Too many attempts. Please wait a moment and try again.",
    "weak_password": "That password is too weak. Try a longer one.",
}

WRONG = "Wrong email/username or password."


def _request(path, payload):
    """POST to Supabase. Returns (data, error)."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None, (
            0,
            "config",
            "Missing .env file. Copy .env.example to .env and fill it in."
        )

    request = urllib.request.Request(
        f"{SUPABASE_URL.rstrip('/')}/{path}",
        data=json.dumps(payload).encode(),
        headers={
            "apikey": SUPABASE_KEY,
            "Content-Type": "application/json"
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response), None

    except urllib.error.HTTPError as error:
        try:
            body = json.load(error)
        except ValueError:
            body = {}

        code = body.get("error_code") or body.get("code") or ""
        message = (
            body.get("msg")
            or body.get("message")
            or body.get("error_description")
            or ""
        )

        return None, (error.code, str(code), str(message))

    except (OSError, ValueError):
        return None, (0, "offline", OFFLINE)


_sessions = {}  # name -> access and refresh tokens, kept only in memory


def _key(name):
    return (name or "").strip().lower()


def _remember(name, data):
    if data and data.get("access_token"):
        _sessions[_key(name)] = {
            "access": data["access_token"],
            "refresh": data.get("refresh_token"),
        }


def sign_up(email, username, password):
    """Register a new user."""
    data, err = _request(
        "auth/v1/signup",
        {
            "email": email,
            "password": password,
            "data": {"username": username},
        }
    )

    if err:
        status, code, message = err

        if code in FRIENDLY:
            return None, FRIENDLY[code]

        if code in ("offline", "config"):
            return None, message

        if status >= 500 or "Database error" in message:
            return None, "That username is already taken. Try another one."

        return None, message or "Could not create the account."

    _remember(username, data)

    return {
        "name": username,
        "confirmed": bool(data.get("access_token"))
    }, None


def sign_in(identifier, password):
    """Login using email or username."""
    identifier = _key(identifier)

    if "@" in identifier:
        data, err = _request(
            "auth/v1/token?grant_type=password",
            {
                "email": identifier,
                "password": password
            }
        )
    else:
        data, err = _request(
            "functions/v1/login",
            {
                "identifier": identifier,
                "password": password
            }
        )

    if err:
        status, code, message = err

        if code in FRIENDLY:
            return None, FRIENDLY[code]

        if code in ("offline", "config"):
            return None, message

        if status in (400, 401, 403, 422):
            return None, WRONG

        return None, "Something went wrong. Please try again."

    _remember(identifier, data)

    name = identifier

    rows, _ = api(
        "GET",
        "profiles?select=username&limit=1",
        identifier
    )

    if rows and rows[0].get("username"):
        name = rows[0]["username"]

    if name != identifier:
        _sessions[_key(name)] = _sessions.pop(_key(identifier))

    return {"name": name}, None


def _http(method, url, token, payload=None):
    headers = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
    }

    if token:
        headers["Authorization"] = "Bearer " + token

    data = None if payload is None else json.dumps(payload).encode()

    request = urllib.request.Request(
        url,
        data=data,
        headers=headers,
        method=method
    )

    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode() or "null")


def _refresh(name):
    session = _sessions.get(_key(name))

    if not session or not session.get("refresh"):
        return False

    try:
        data = _http(
            "POST",
            f"{SUPABASE_URL.rstrip('/')}/auth/v1/token?grant_type=refresh_token",
            None,
            {"refresh_token": session["refresh"]}
        )

    except (OSError, ValueError):
        return False

    _remember(name, data)
    return True


def sign_out(name):
    """Clear the user's local session and request Supabase logout."""
    session = _sessions.pop(_key(name), None)

    if not session:
        return True

    try:
        _http(
            "POST",
            f"{SUPABASE_URL.rstrip('/')}/auth/v1/logout",
            session["access"]
        )

    except (urllib.error.HTTPError, OSError, ValueError):
        pass

    return True


def api(method, path, name, payload=None):
    """Call the database as this logged-in user."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None, "Missing .env settings."

    url = f"{SUPABASE_URL.rstrip('/')}/rest/v1/{path}"

    for attempt in (1, 2):
        session = _sessions.get(_key(name))

        if not session:
            return None, "Not logged in."

        try:
            return _http(
                method,
                url,
                session["access"],
                payload
            ), None

        except urllib.error.HTTPError as error:
            if error.code == 401 and attempt == 1 and _refresh(name):
                continue

            return None, f"Error {error.code}"

        except (OSError, ValueError):
            return None, OFFLINE

    return None, "Error"

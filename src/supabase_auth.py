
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
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response), None

    except urllib.error.HTTPError as error:
        try:
            body = json.load(error)
        except (ValueError, AttributeError):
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


_sessions = {}  # username/email -> access and refresh tokens


def _key(email):
    return (email or "").strip().lower()


def _remember(email, data):
    if data and data.get("access_token"):
        _sessions[_key(email)] = {
            "access": data["access_token"],
            "refresh": data.get("refresh_token"),
        }


# =========================================================
# RESEND CONFIRMATION EMAIL
# =========================================================

def resend_confirmation(email):
    """Resend the signup confirmation email."""

    data, err = _request(
        "auth/v1/resend",
        {
            "type": "signup",
            "email": email
        }
    )

    if err:
        status, code, message = err

        if code in FRIENDLY:
            return None, FRIENDLY[code]

        if code in ("offline", "config"):
            return None, message

        lower_message = message.lower()

        if (
            "already confirmed" in lower_message
            or "already been confirmed" in lower_message
        ):
            return None, (
                "This email is already confirmed. Please log in."
            )

        return None, (
            message or "Could not resend confirmation email."
        )

    return data, None


# =========================================================
# SIGN UP
# =========================================================

def sign_up(email, username, password):
    """Register a new user or resend confirmation for an existing account."""

    email = _key(email)
    username = _key(username)

    data, err = _request(
        "auth/v1/signup",
        {
            "email": email,
            "password": password,
            "data": {
                "username": username
            },
        }
    )

    if err:
        status, code, message = err

        if code in FRIENDLY:
            return None, FRIENDLY[code]

        if code in ("offline", "config"):
            return None, message

        if "Database error" in message:
            return None, (
                "That username is already taken. Try another one."
            )

        return None, message or "Could not create the account."

    identities = data.get("identities")

    # -----------------------------------------------------
    # EXISTING EMAIL ACCOUNT
    # -----------------------------------------------------

    if identities == []:

        resend_data, resend_error = resend_confirmation(email)

        if resend_error:
            return None, resend_error

        return None, (
            "This email already has an account. "
            "If it is not confirmed, a confirmation email "
            "has been requested again. Otherwise, please log in."
        )

    # -----------------------------------------------------
    # NEW ACCOUNT
    # -----------------------------------------------------

    _remember(email, data)

    return {
        "name": username,
        "confirmed": bool(data.get("access_token"))
    }, None



# =========================================================
# SIGN IN
# =========================================================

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

    # A valid session is required for database and upload access.
    if not data or not data.get("access_token"):
        return None, (
            "Login did not return a valid session. "
            "Please try again."
        )

    _remember(identifier, data)

    # Find the account username using the authenticated session.
    name = identifier

    rows, profile_error = api(
        "GET",
        "profiles?select=username&limit=1",
        identifier
    )

    if (
        rows
        and isinstance(rows, list)
        and rows[0].get("username")
    ):
        name = rows[0]["username"]

    # Move the session from email/identifier to username.
    if name != identifier:
        session = _sessions.pop(_key(identifier), None)

        if session:
            _sessions[_key(name)] = session

    return {"name": name}, None

# =========================================================
# HTTP REQUEST
# =========================================================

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
        text = response.read().decode() or "null"
        return json.loads(text)


# =========================================================
# REFRESH SESSION
# =========================================================

def _refresh(name):
    session = _sessions.get(_key(name))

    if not session or not session.get("refresh"):
        return False

    try:
        data = _http(
            "POST",
            f"{SUPABASE_URL.rstrip('/')}/auth/v1/token?grant_type=refresh_token",
            None,
            {
                "refresh_token": session["refresh"]
            }
        )

    except (urllib.error.HTTPError, OSError, ValueError):
        return False

    _remember(name, data)
    return True


# =========================================================
# SIGN OUT
# =========================================================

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


# =========================================================
# DATABASE API
# =========================================================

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

            try:
                detail = json.load(error).get("message", "")
            except (ValueError, AttributeError):
                detail = ""

            return None, f"Error {error.code} {detail}".strip()

        except (OSError, ValueError):
            return None, OFFLINE

    return None, "Error"

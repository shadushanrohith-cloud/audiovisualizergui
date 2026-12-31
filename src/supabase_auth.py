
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

    identifier = (identifier or "").strip()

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
# GET USER EMAIL
# =========================================================

def get_user_email(name):
    """Get the authenticated user's email from Supabase."""

    session = _sessions.get(_key(name))

    if not session:
        return None

    try:
        data = _http(
            "GET",
            f"{SUPABASE_URL.rstrip('/')}/auth/v1/user",
            session["access"]
        )

        return data.get("email")

    except urllib.error.HTTPError as error:
        if error.code == 401 and _refresh(name):
            session = _sessions.get(_key(name))

            if session:
                try:
                    data = _http(
                        "GET",
                        f"{SUPABASE_URL.rstrip('/')}/auth/v1/user",
                        session["access"]
                    )
                    return data.get("email")
                except (urllib.error.HTTPError, OSError, ValueError):
                    return None

        return None

    except (OSError, ValueError):
        return None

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

# =========================================================
# PROFILE MANAGEMENT
# =========================================================

def update_username(name, new_username):
    """Update username and keep the current session active."""

    new_username = (new_username or "").strip()

    if not new_username:
        return False, "Username cannot be empty."

    if not (
        3 <= len(new_username) <= 20
        and new_username.replace("_", "").isalnum()
    ):
        return False, (
            "Username must be 3-20 characters "
            "and contain only letters, numbers, and underscores."
        )

    user_id = get_auth_user_id(name)

    if not user_id:
        return False, "Could not identify your account."

    rows, error = api(
        "PATCH",
        f"profiles?user_id=eq.{user_id}&select=username",
        name,
        {"username": new_username}
    )

    if error:
        if "duplicate" in error.lower() or "unique" in error.lower():
            return False, "That username is already taken."

        return False, error

    # Move the active session to the new username.
    old_key = _key(name)
    new_key = _key(new_username)

    session = _sessions.pop(old_key, None)

    if session:
        _sessions[new_key] = session

    return True, None


def get_auth_user_id(name):
    """Get the authenticated user's Supabase ID."""

    session = _sessions.get(_key(name))

    if not session:
        return None

    try:
        data = _http(
            "GET",
            f"{SUPABASE_URL.rstrip('/')}/auth/v1/user",
            session["access"]
        )

        return data.get("id")

    except urllib.error.HTTPError as error:
        if error.code == 401 and _refresh(name):
            return get_auth_user_id(name)

        return None

    except (OSError, ValueError):
        return None

# =========================================================
# PROFILE PHOTO UPLOAD
# =========================================================

def upload_profile_photo(name, file_path):
    """Upload a profile photo to the user's Supabase Storage folder."""

    user_id = get_auth_user_id(name)

    if not user_id:
        return None, "Could not identify the logged-in user."

    extension = os.path.splitext(file_path)[1].lower()

    allowed_extensions = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp"
    }

    if extension not in allowed_extensions:
        return None, "Please select a JPG, PNG, or WEBP image."

    try:
        with open(file_path, "rb") as image_file:
            image_data = image_file.read()

        if len(image_data) > 2 * 1024 * 1024:
            return None, "Image must be smaller than 2 MB."

        content_type = allowed_extensions[extension]
        object_path = f"{user_id}/profile{extension}"

        request = urllib.request.Request(
            f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/profile-photos/{object_path}",
            data=image_data,
            headers={
                "apikey": SUPABASE_KEY,
                "Authorization": "Bearer " + _sessions[_key(name)]["access"],
                "Content-Type": content_type,
                "x-upsert": "true"
            },
            method="POST"
        )

        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()

        public_url = (
            f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/public/"
            f"profile-photos/{object_path}"
        )

        return public_url, None

    except urllib.error.HTTPError as error:
        try:
            detail = error.read().decode()
        except OSError:
            detail = ""

        return None, f"Photo upload failed: {detail or error.code}"

    except (OSError, KeyError, ValueError):
        return None, OFFLINE

# =========================================================
# SAVE PROFILE PHOTO URL
# =========================================================

def save_profile_photo_url(name, photo_url):
    """Save the uploaded profile photo URL in the user's profile."""

    user_id = get_auth_user_id(name)

    if not user_id:
        return False, "Could not identify the logged-in user."

    rows, error = api(
        "PATCH",
        f"profiles?user_id=eq.{user_id}",
        name,
        {
            "avatar_url": photo_url
        }
    )

    if error:
        return False, error

    return True, None


def get_profile_photo_url(name):
    """Get the saved profile photo URL."""

    rows, error = api(
        "GET",
        "profiles?select=avatar_url&limit=1",
        name
    )

    if error:
        return None

    if rows and isinstance(rows, list):
        return rows[0].get("avatar_url")

    return None

def remove_profile_photo(name):
    """Remove the user's profile photo from Supabase Storage."""

    user_id = get_auth_user_id(name)

    if not user_id:
        return False, "Could not identify the logged-in user."

    photo_url = get_profile_photo_url(name)

    if photo_url:
        try:
            object_path = photo_url.split(
                "/storage/v1/object/public/profile-photos/",
                1
            )[1].split("?", 1)[0]

            session = _sessions.get(_key(name))

            if not session:
                return False, "Not logged in."

            request = urllib.request.Request(
                f"{SUPABASE_URL.rstrip('/')}/storage/v1/object/profile-photos",
                data=json.dumps({"prefixes": [object_path]}).encode(),
                headers={
                    "apikey": SUPABASE_KEY,
                    "Authorization": "Bearer " + session["access"],
                    "Content-Type": "application/json"
                },
                method="DELETE"
            )

            with urllib.request.urlopen(request, timeout=20) as response:
                response.read()

        except urllib.error.HTTPError as error:
            return False, f"Photo delete failed: {error.code}"

        except (OSError, KeyError, ValueError, IndexError):
            return False, OFFLINE

    success, error = save_profile_photo_url(name, None)

    if not success:
        return False, error

    return True, None

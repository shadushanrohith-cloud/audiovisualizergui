"""Register and log in with Supabase Auth (no extra packages needed)."""
import json
import os
import urllib.error
import urllib.request

def _env_paths():
    here = os.path.dirname(os.path.abspath(__file__))
    return [
        os.path.join(os.path.dirname(here), ".env"),   # project folder
        os.path.join(here, ".env"),                      # src folder
        os.path.join(os.getcwd(), ".env"),               # where you ran Python
    ]


def _read_env():
    """Read KEY=value lines from the first .env file found."""
    values = {}
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return values
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):       # saved as UTF-16 by PowerShell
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
SUPABASE_KEY = _env.get("SUPABASE_PUBLISHABLE_KEY") or _env.get("SUPABASE_KEY", "")


def _post(path, email, password):
    """Return (data, error_message)."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        found = [p for p in _env_paths() if os.path.exists(p)]
        if not found:
            return None, "No .env file found. Put it in: " + _env_paths()[0]
        return None, "The .env file needs SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY."
    request = urllib.request.Request(
        f"{SUPABASE_URL.rstrip('/')}/auth/v1/{path}",
        data=json.dumps({"email": email, "password": password}).encode(),
        headers={"apikey": SUPABASE_KEY, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response), None
    except urllib.error.HTTPError as error:
        try:
            body = json.load(error)
        except ValueError:
            body = {}
        return None, body.get("msg") or body.get("error_description") or f"Error {error.code}"
    except (OSError, ValueError):
        return None, "Can't reach the server. Check your internet."


def sign_up(email, password):
    return _post("signup", email, password)


def sign_in(email, password):
    return _post("token?grant_type=password", email, password)
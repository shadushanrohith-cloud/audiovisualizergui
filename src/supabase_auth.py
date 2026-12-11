"""Register and log in with Supabase Auth (no extra packages needed)."""
import json
import urllib.error
import urllib.request

# Paste your own values. Use the PUBLISHABLE key only, never the secret key.
SUPABASE_URL = "https://snxrbkolfgfqfclwqhps.supabase.co"
SUPABASE_KEY = "sb_publishable_E4ES-ickVAFzoho0ceXtJA_W4NA8cLT"


def _post(path, email, password):
    """Return (data, error_message)."""
    if "YOUR" in SUPABASE_URL + SUPABASE_KEY:
        return None, "Add your Supabase URL and key in supabase_auth.py."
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

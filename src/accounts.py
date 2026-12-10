import json
import os
import hashlib
import secrets


DATA_FILE = "accounts_data.json"

FREE_LIFETIME_UPLOAD_LIMIT = 3
FREE_STORAGE_LIMIT = 3


class AccountManager:
    """Manages user accounts, authentication and subscriptions."""

    def __init__(self, storage_file=DATA_FILE):

        self.storage_file = storage_file
        self.current_user = None
        self.current_username = None

        self._accounts = self._load_accounts()

    # --------------------------------------------------
    # USERNAME HELPER
    # --------------------------------------------------

    def _clean_username(self, username):

        if not username:
            return None

        return username.strip().lower()

    # --------------------------------------------------
    # ACCOUNT DATA MANAGEMENT
    # --------------------------------------------------

    def _load_accounts(self):

        if not os.path.exists(self.storage_file):
            return {}

        try:

            with open(
                self.storage_file,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            return data if isinstance(data, dict) else {}

        except (json.JSONDecodeError, OSError) as error:

            print(f"[Accounts] Error loading accounts: {error}")
            return {}

    def _save_accounts(self):

        try:

            directory = os.path.dirname(
                os.path.abspath(self.storage_file)
            )

            os.makedirs(directory, exist_ok=True)

            with open(
                self.storage_file,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    self._accounts,
                    file,
                    indent=4
                )

            return True

        except Exception as error:

            print(f"[Accounts] Error saving accounts: {error}")
            return False

    def _ensure_account_defaults(self, username):

        username = self._clean_username(username)
        user = self._accounts.get(username)

        if user is None:
            return False

        changed = False

        if "subscription" not in user:
            user["subscription"] = None
            changed = True

        if "lifetime_uploads" not in user:
            user["lifetime_uploads"] = 0
            changed = True

        return changed

    # --------------------------------------------------
    # PASSWORD SECURITY
    # --------------------------------------------------

    def _hash_password(self, password, salt=None):

        if not salt:
            salt = secrets.token_hex(16)

        key = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            100000
        )

        return key.hex(), salt

    # --------------------------------------------------
    # REGISTRATION
    # --------------------------------------------------

    def has_accounts(self):

        return len(self._accounts) > 0

    def register_user(self, username, password):

        username_clean = self._clean_username(username)

        if not username_clean:
            return False, "Username cannot be empty."

        if len(password) < 4:
            return False, "Password must be at least 4 characters."

        if username_clean in self._accounts:
            return False, "Username already exists."

        password_hash, salt = self._hash_password(password)

        self._accounts[username_clean] = {

            "display_name": username.strip(),
            "hash": password_hash,
            "salt": salt,

            # New accounts have no selected plan yet.
            # TracksPage assigns Free automatically.
            "subscription": None,

            "lifetime_uploads": 0
        }

        if not self._save_accounts():

            del self._accounts[username_clean]

            return False, "Could not save your account."

        return True, "Account created successfully!"

    # --------------------------------------------------
    # LOGIN
    # --------------------------------------------------

    def authenticate_user(self, username, password):

        username_clean = self._clean_username(username)

        if not username_clean:
            return False, "Username cannot be empty."

        user_data = self._accounts.get(username_clean)

        if not user_data:
            return False, "User not found."

        password_hash, _ = self._hash_password(
            password,
            user_data["salt"]
        )

        if secrets.compare_digest(
            password_hash,
            user_data["hash"]
        ):

            self.current_username = username_clean
            self.current_user = user_data["display_name"]

            if self._ensure_account_defaults(username_clean):
                self._save_accounts()

            return True, f"Welcome back, {self.current_user}!"

        return False, "Invalid password."

    # --------------------------------------------------
    # ACCOUNT INFORMATION
    # --------------------------------------------------

    def get_current_account_key(self):

        return self.current_username

    def get_account_info(self, username=None):

        username = self._clean_username(
            username or self.current_username
        )

        if not username:
            return None

        return self._accounts.get(username)

    def is_logged_in(self):

        return self.current_user is not None

    # --------------------------------------------------
    # SUBSCRIPTION MANAGEMENT
    # --------------------------------------------------

    def get_subscription(self, username=None):

        username = self._clean_username(
            username or self.current_username
        )

        if not username:
            return None

        user = self._accounts.get(username)

        if not user:
            return None

        return user.get("subscription")

    def has_selected_subscription(self, username=None):

        return self.get_subscription(username) in ("free", "pro")

    def set_subscription(self, username, plan):

        username = self._clean_username(username)

        if not username:
            return False

        plan = plan.lower().strip()

        if plan not in ("free", "pro"):
            return False

        user = self._accounts.get(username)

        if not user:
            return False

        old_plan = user.get("subscription")

        user["subscription"] = plan

        if not self._save_accounts():

            user["subscription"] = old_plan
            return False

        print(
            f"[Subscription] {username} selected {plan.upper()}."
        )

        return True

    # --------------------------------------------------
    # LIFETIME UPLOAD COUNT
    # --------------------------------------------------

    def get_lifetime_uploads(self, username=None):

        username = self._clean_username(
            username or self.current_username
        )

        if not username:
            return 0

        user = self._accounts.get(username)

        if not user:
            return 0

        return int(user.get("lifetime_uploads", 0))

    def get_lifetime_upload_limit(self, username=None):

        if self.get_subscription(username) == "pro":
            return None

        return FREE_LIFETIME_UPLOAD_LIMIT

    def can_upload_lifetime(self, username=None):

        username = self._clean_username(
            username or self.current_username
        )

        if not username:
            return False

        plan = self.get_subscription(username)

        if plan == "pro":
            return True

        if plan != "free":
            return False

        return (
            self.get_lifetime_uploads(username)
            < FREE_LIFETIME_UPLOAD_LIMIT
        )

    def sync_uploads(self, username, stored_count):
        """Count tracks already in the library as used uploads."""
        username = self._clean_username(username)
        user = self._accounts.get(username)

        if user and stored_count > int(user.get("lifetime_uploads", 0)):
            user["lifetime_uploads"] = stored_count
            self._save_accounts()

    def record_upload(self, username=None):

        username = self._clean_username(
            username or self.current_username
        )

        if not username:
            return False

        user = self._accounts.get(username)

        if not user:
            return False

        plan = user.get("subscription")

        if plan not in ("free", "pro"):
            return False

        current_count = int(
            user.get("lifetime_uploads", 0)
        )

        # Free users cannot exceed their lifetime limit.
        if (
            plan == "free"
            and current_count >= FREE_LIFETIME_UPLOAD_LIMIT
        ):
            return False

        user["lifetime_uploads"] = current_count + 1

        if not self._save_accounts():

            user["lifetime_uploads"] = current_count
            return False

        return True

    # --------------------------------------------------
    # SIMULTANEOUS STORAGE LIMITS
    # --------------------------------------------------

    def get_storage_limit(self, username=None):

        if self.get_subscription(username) == "pro":
            return None

        return FREE_STORAGE_LIMIT

    def can_store_track(self, current_stored_count, username=None):

        username = self._clean_username(
            username or self.current_username
        )

        if not username:
            return False

        plan = self.get_subscription(username)

        if plan == "pro":
            return True

        if plan != "free":
            return False

        return current_stored_count < FREE_STORAGE_LIMIT

    # --------------------------------------------------
    # LOGOUT
    # --------------------------------------------------

    def logout(self):

        self.current_user = None
        self.current_username = None


# Shared account manager instance
account_manager = AccountManager()

from getpass import getpass
from uuid import uuid4
import secrets

import httpx


BASE_URL = "http://127.0.0.1:8000"

HEADERS = {
    "Origin": BASE_URL,
    "X-CSRF-Protection": "1",
}


class UserManagementTester:

    def __init__(self):

        self.passed = 0
        self.failed = 0

        self.test_user_id = None
        self.admin_id = None

        suffix = uuid4().hex[:10]

        self.username = f"rbac_test_{suffix}"
        self.email = f"{self.username}@example.com"

        self.password = secrets.token_urlsafe(24)
        self.new_password = secrets.token_urlsafe(24)

        self.admin = httpx.Client(
            base_url=BASE_URL,
            headers=HEADERS,
            timeout=30,
        )

        self.user = httpx.Client(
            base_url=BASE_URL,
            headers=HEADERS,
            timeout=30,
        )

        self.anonymous = httpx.Client(
            base_url=BASE_URL,
            headers=HEADERS,
            timeout=30,
        )

    # ======================================================
    # TEST HELPERS
    # ======================================================

    def check(self, name, actual, expected):

        success = actual == expected

        if success:
            self.passed += 1
            label = "PASS"
        else:
            self.failed += 1
            label = "FAIL"

        print(
            f"[{label}] {name} | "
            f"Expected: {expected} | Actual: {actual}"
        )

        return success

    def section(self, name):

        print(f"\n===== {name} =====")

    def login(
        self,
        client,
        username,
        password,
        expected=200,
        name="Login",
    ):

        client.headers.pop("Authorization", None)
        client.cookies.clear()

        response = client.post(
            "/api/auth/login",
            json={
                "username": username,
                "password": password,
            },
        )

        self.check(
            name,
            response.status_code,
            expected,
        )

        if response.status_code == 200:

            token = response.json()["access_token"]

            client.headers["Authorization"] = (
                f"Bearer {token}"
            )

        return response

    def request(
        self,
        client,
        method,
        endpoint,
        expected,
        name,
        **kwargs,
    ):

        response = client.request(
            method,
            endpoint,
            **kwargs,
        )

        self.check(
            name,
            response.status_code,
            expected,
        )

        return response

    @property
    def user_endpoint(self):

        return f"/api/users/{self.test_user_id}"

    # ======================================================
    # ADMIN LOGIN
    # ======================================================

    def authenticate_admin(self):

        self.section("ADMIN AUTHENTICATION")

        username = input(
            "Administrator username: "
        ).strip()

        password = getpass(
            "Administrator password: "
        )

        response = self.login(
            self.admin,
            username,
            password,
            name="Administrator login",
        )

        del password

        if response.status_code != 200:
            return False

        response = self.request(
            self.admin,
            "GET",
            "/api/auth/me",
            200,
            "Administrator profile",
        )

        if response.status_code != 200:
            return False

        profile = response.json()

        self.admin_id = profile["id"]

        return self.check(
            "Administrator role",
            profile["role"],
            "admin",
        )

    # ======================================================
    # ANONYMOUS ACCESS
    # ======================================================

    def test_anonymous(self):

        self.section("ANONYMOUS ACCESS")

        self.request(
            self.anonymous,
            "GET",
            "/api/users",
            401,
            "Anonymous user listing",
        )

        self.request(
            self.anonymous,
            "GET",
            "/api/users/roles",
            401,
            "Anonymous role listing",
        )

    # ======================================================
    # USER CREATION
    # ======================================================

    def test_create_user(self):

        self.section("USER CREATION")

        payload = {
            "username": self.username,
            "email": self.email,
            "full_name": "Automated Test Operator",
            "password": self.password,
            "role": "user",
        }

        response = self.request(
            self.admin,
            "POST",
            "/api/users",
            201,
            "Create standard user",
            json=payload,
        )

        if response.status_code != 201:
            return False

        user = response.json()

        self.test_user_id = user["id"]

        self.check(
            "Created user role",
            user["role"],
            "user",
        )

        self.check(
            "Created account active",
            user["is_active"],
            True,
        )

        self.check(
            "Created account unlocked",
            user["is_locked"],
            False,
        )

        self.check(
            "Password hash not exposed",
            "password_hash" in user,
            False,
        )

        self.check(
            "Plain password not exposed",
            self.password in response.text,
            False,
        )

        self.request(
            self.admin,
            "POST",
            "/api/users",
            409,
            "Duplicate account rejection",
            json=payload,
        )

        invalid_payload = {
            **payload,
            "username": f"invalid_{uuid4().hex[:8]}",
            "email": "invalid-email",
        }

        self.request(
            self.admin,
            "POST",
            "/api/users",
            422,
            "Invalid email rejection",
            json=invalid_payload,
        )

        invalid_payload = {
            **payload,
            "password": "short-test",
        }

        response = self.request(
            self.admin,
            "POST",
            "/api/users",
            422,
            "Short password rejection",
            json=invalid_payload,
        )

        self.check(
            "Invalid password not exposed",
            "short-test" in response.text,
            False,
        )

        return True

    # ======================================================
    # READ OPERATIONS
    # ======================================================

    def test_read_operations(self):

        self.section("USER READ OPERATIONS")

        response = self.request(
            self.admin,
            "GET",
            "/api/users",
            200,
            "List users",
        )

        if response.status_code == 200:

            self.check(
                "List contains no password hashes",
                "password_hash" in response.text,
                False,
            )

        self.request(
            self.admin,
            "GET",
            "/api/users/roles",
            200,
            "List roles",
        )

        self.request(
            self.admin,
            "GET",
            self.user_endpoint,
            200,
            "Retrieve user details",
        )

        response = self.request(
            self.admin,
            "GET",
            "/api/users",
            200,
            "Search users",
            params={
                "search": self.username,
                "role": "user",
                "is_active": "true",
            },
        )

        if response.status_code == 200:

            users = response.json()["users"]

            found = any(
                user["id"] == self.test_user_id
                for user in users
            )

            self.check(
                "Search finds test user",
                found,
                True,
            )

    # ======================================================
    # STANDARD USER ACCESS
    # ======================================================

    def test_standard_user(self):

        self.section("STANDARD USER ACCESS")

        response = self.login(
            self.user,
            self.username,
            self.password,
            name="Standard user login",
        )

        if response.status_code != 200:
            return False

        endpoints = [
            ("GET", "/api/users", {}),
            ("GET", "/api/users/roles", {}),
            ("GET", self.user_endpoint, {}),
            (
                "POST",
                "/api/users",
                {
                    "username": f"denied_{uuid4().hex[:8]}",
                    "email": f"{uuid4().hex}@example.com",
                    "full_name": "Denied Test",
                    "password": secrets.token_urlsafe(24),
                    "role": "user",
                },
            ),
            (
                "PATCH",
                self.user_endpoint,
                {"full_name": "Unauthorized Update"},
            ),
            (
                "PATCH",
                f"{self.user_endpoint}/role",
                {"role": "admin"},
            ),
            (
                "POST",
                f"{self.user_endpoint}/disable",
                {},
            ),
            (
                "POST",
                f"{self.user_endpoint}/enable",
                {},
            ),
            (
                "POST",
                f"{self.user_endpoint}/lock",
                {},
            ),
            (
                "POST",
                f"{self.user_endpoint}/unlock",
                {},
            ),
            (
                "POST",
                f"{self.user_endpoint}/reset-password",
                {
                    "new_password": self.new_password,
                    "confirm_password": self.new_password,
                },
            ),
            (
                "POST",
                f"{self.user_endpoint}/revoke-sessions",
                {},
            ),
        ]

        for method, endpoint, payload in endpoints:

            kwargs = {}

            if payload:
                kwargs["json"] = payload

            response = self.request(
                self.user,
                method,
                endpoint,
                403,
                f"Reject {method} {endpoint}",
                **kwargs,
            )

            if response.status_code != 403:
                return False

        return True

    # ======================================================
    # PROFILE UPDATE
    # ======================================================

    def test_update_user(self):

        self.section("PROFILE UPDATE")

        response = self.request(
            self.admin,
            "PATCH",
            self.user_endpoint,
            200,
            "Update full name",
            json={
                "full_name": "Updated Test Operator",
            },
        )

        if response.status_code == 200:

            self.check(
                "Updated name saved",
                response.json()["full_name"],
                "Updated Test Operator",
            )

        self.request(
            self.admin,
            "PATCH",
            self.user_endpoint,
            422,
            "Reject mass assignment",
            json={
                "full_name": "Unauthorized Fields",
                "role": "admin",
                "is_active": False,
            },
        )

    # ======================================================
    # DISABLE AND ENABLE
    # ======================================================

    def test_account_status(self):

        self.section("DISABLE AND ENABLE ACCOUNT")

        response = self.request(
            self.admin,
            "POST",
            f"{self.user_endpoint}/disable",
            200,
            "Disable user",
        )

        if response.status_code != 200:
            return False

        self.request(
            self.user,
            "GET",
            "/api/auth/me",
            401,
            "Disabled session rejected",
        )

        self.login(
            self.user,
            self.username,
            self.password,
            expected=401,
            name="Disabled account login rejected",
        )

        response = self.request(
            self.admin,
            "POST",
            f"{self.user_endpoint}/enable",
            200,
            "Enable user",
        )

        if response.status_code != 200:
            return False

        response = self.login(
            self.user,
            self.username,
            self.password,
            name="Enabled account login",
        )

        return response.status_code == 200

    # ======================================================
    # LOCK AND UNLOCK
    # ======================================================

    def test_account_lock(self):

        self.section("LOCK AND UNLOCK ACCOUNT")

        response = self.request(
            self.admin,
            "POST",
            f"{self.user_endpoint}/lock",
            200,
            "Lock account",
        )

        if response.status_code != 200:
            return False

        self.request(
            self.user,
            "GET",
            "/api/auth/me",
            401,
            "Locked session rejected",
        )

        self.login(
            self.user,
            self.username,
            self.password,
            expected=401,
            name="Locked account login rejected",
        )

        response = self.request(
            self.admin,
            "POST",
            f"{self.user_endpoint}/unlock",
            200,
            "Unlock account",
        )

        if response.status_code != 200:
            return False

        response = self.login(
            self.user,
            self.username,
            self.password,
            name="Unlocked account login",
        )

        return response.status_code == 200

    # ======================================================
    # PASSWORD RESET
    # ======================================================

    def test_password_reset(self):

        self.section("PASSWORD RESET")

        response = self.request(
            self.admin,
            "POST",
            f"{self.user_endpoint}/reset-password",
            200,
            "Reset user password",
            json={
                "new_password": self.new_password,
                "confirm_password": self.new_password,
            },
        )

        if response.status_code != 200:
            return False

        self.request(
            self.user,
            "GET",
            "/api/auth/me",
            401,
            "Password reset revokes session",
        )

        self.login(
            self.user,
            self.username,
            self.password,
            expected=401,
            name="Old password rejected",
        )

        response = self.login(
            self.user,
            self.username,
            self.new_password,
            name="New password accepted",
        )

        return response.status_code == 200

    # ======================================================
    # SESSION REVOCATION
    # ======================================================

    def test_session_revocation(self):

        self.section("SESSION REVOCATION")

        self.request(
            self.admin,
            "POST",
            f"{self.user_endpoint}/revoke-sessions",
            200,
            "Revoke user sessions",
        )

        self.request(
            self.user,
            "GET",
            "/api/auth/me",
            401,
            "Revoked JWT rejected",
        )

        self.request(
            self.user,
            "POST",
            "/api/auth/refresh",
            401,
            "Revoked refresh token rejected",
        )

    # ======================================================
    # ROLE MANAGEMENT
    # ======================================================

    def test_role_management(self):

        self.section("ROLE MANAGEMENT")

        response = self.request(
            self.admin,
            "PATCH",
            f"{self.user_endpoint}/role",
            200,
            "Promote user to administrator",
            json={"role": "admin"},
        )

        if response.status_code != 200:
            return False

        response = self.login(
            self.user,
            self.username,
            self.new_password,
            name="Promoted account login",
        )

        if response.status_code != 200:
            return False

        response = self.request(
            self.user,
            "GET",
            "/api/auth/me",
            200,
            "Promoted account profile",
        )

        if response.status_code == 200:

            self.check(
                "Promoted account role",
                response.json()["role"],
                "admin",
            )

        self.request(
            self.user,
            "GET",
            "/api/users",
            200,
            "Promoted account administrator access",
        )

        response = self.request(
            self.admin,
            "PATCH",
            f"{self.user_endpoint}/role",
            200,
            "Demote administrator to user",
            json={"role": "user"},
        )

        if response.status_code != 200:
            return False

        self.request(
            self.user,
            "GET",
            "/api/auth/me",
            401,
            "Role change revokes previous session",
        )

        response = self.login(
            self.user,
            self.username,
            self.new_password,
            name="Demoted account login",
        )

        if response.status_code != 200:
            return False

        self.request(
            self.user,
            "GET",
            "/api/users",
            403,
            "Demoted account administrator access denied",
        )

        return True

    # ======================================================
    # ADMINISTRATOR PROTECTION
    # ======================================================

    def test_admin_protection(self):

        self.section("ADMINISTRATOR PROTECTION")

        endpoint = f"/api/users/{self.admin_id}"

        self.request(
            self.admin,
            "POST",
            f"{endpoint}/disable",
            409,
            "Prevent administrator self-disable",
        )

        self.request(
            self.admin,
            "POST",
            f"{endpoint}/lock",
            409,
            "Prevent administrator self-lock",
        )

        self.request(
            self.admin,
            "PATCH",
            f"{endpoint}/role",
            409,
            "Prevent administrator self-demotion",
            json={"role": "user"},
        )

    # ======================================================
    # CLEANUP
    # ======================================================

    def cleanup(self):

        self.section("CLEANUP")

        try:

            if self.test_user_id is not None:

                self.request(
                    self.admin,
                    "PATCH",
                    f"{self.user_endpoint}/role",
                    200,
                    "Restore test account standard role",
                    json={"role": "user"},
                )

                self.request(
                    self.admin,
                    "POST",
                    f"{self.user_endpoint}/disable",
                    200,
                    "Disable temporary test account",
                )

        except httpx.RequestError as error:

            self.failed += 1
            print(f"[FAIL] Cleanup: {error}")

        finally:

            for client in (self.user, self.admin):

                try:
                    client.post("/api/auth/logout")
                except httpx.RequestError:
                    pass

            self.admin.close()
            self.user.close()
            self.anonymous.close()

    # ======================================================
    # RUN ALL TESTS
    # ======================================================

    def run(self):

        print("=" * 70)
        print("INDUSTRIAL IoT PLATFORM")
        print("USER MANAGEMENT SECURITY TESTS")
        print("=" * 70)

        try:

            if not self.authenticate_admin():
                return

            self.test_anonymous()

            if not self.test_create_user():
                return

            self.test_read_operations()

            if not self.test_standard_user():
                return

            self.test_update_user()

            if not self.test_account_status():
                return

            if not self.test_account_lock():
                return

            if not self.test_password_reset():
                return

            self.test_session_revocation()

            if not self.test_role_management():
                return

            self.test_admin_protection()

        except Exception as error:

            self.failed += 1

            print(
                f"\n[FAIL] Unexpected error: "
                f"{type(error).__name__}"
            )

        finally:

            self.cleanup()

            print("\n" + "=" * 70)
            print(f"Total tests : {self.passed + self.failed}")
            print(f"Passed      : {self.passed}")
            print(f"Failed      : {self.failed}")
            print("=" * 70)

            if self.failed:

                print(
                    "RESULT: USER MANAGEMENT TESTS FAILED"
                )

            else:

                print(
                    "RESULT: ALL USER MANAGEMENT TESTS PASSED"
                )


if __name__ == "__main__":

    tester = UserManagementTester()

    tester.run()

    raise SystemExit(
        1 if tester.failed else 0
    )

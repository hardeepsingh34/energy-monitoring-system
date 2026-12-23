from getpass import getpass

import httpx


BASE_URL = "http://127.0.0.1:8000"

REQUEST_HEADERS = {
    "Origin": BASE_URL,
    "X-CSRF-Protection": "1",
}


TEST_CASES = [
    ("/api/rbac-test/authenticated", 200, 200),
    ("/api/rbac-test/dashboard", 200, 200),
    ("/api/rbac-test/meter-delete", 200, 403),
    ("/api/rbac-test/multiple-permissions", 200, 403),
    ("/api/rbac-test/any-permission", 200, 200),
    ("/api/rbac-test/admin", 200, 403),

    # Actual business endpoints

    ("/api/devices", 200, 200),
    ("/api/dashboard/overview", 200, 200),
    ("/api/network/interfaces", 200, 403),
    ("/api/drivers", 200, 403),
]


class RBACTester:

    def __init__(self):

        self.passed = 0
        self.failed = 0

    def check(self, name, actual, expected):

        success = actual == expected

        if success:
            self.passed += 1
            result = "PASS"
        else:
            self.failed += 1
            result = "FAIL"

        print(
            f"[{result}] {name} | "
            f"Expected: {expected} | "
            f"Actual: {actual}"
        )

        return success

    def test_anonymous(self):

        print("\n===== ANONYMOUS ACCESS =====")

        with httpx.Client(
            base_url=BASE_URL,
            timeout=30
        ) as client:

            response = client.get("/api/health")

            self.check(
                "Public health endpoint",
                response.status_code,
                200
            )

            for endpoint, _, _ in TEST_CASES:

                response = client.get(endpoint)

                self.check(
                    endpoint,
                    response.status_code,
                    401
                )

            response = client.get(
                "/api/devices",
                headers={
                    "Authorization": "Bearer invalid-token"
                }
            )

            self.check(
                "Invalid JWT rejection",
                response.status_code,
                401
            )

    def test_role(self, expected_role):

        print(
            f"\n===== {expected_role.upper()} TEST ====="
        )

        username = input("Username: ").strip()

        password = getpass("Password: ")

        with httpx.Client(
            base_url=BASE_URL,
            headers=REQUEST_HEADERS,
            timeout=30
        ) as client:

            # ==================================
            # LOGIN
            # ==================================

            response = client.post(
                "/api/auth/login",
                json={
                    "username": username,
                    "password": password,
                }
            )

            del password

            if not self.check(
                "Login",
                response.status_code,
                200
            ):

                print(
                    "Login failed. "
                    "Check credentials and account status."
                )

                return

            access_token = response.json()[
                "access_token"
            ]

            client.headers["Authorization"] = (
                f"Bearer {access_token}"
            )

            try:

                # ==============================
                # VERIFY USER PROFILE
                # ==============================

                response = client.get(
                    "/api/auth/me"
                )

                if not self.check(
                    "Current user profile",
                    response.status_code,
                    200
                ):
                    return

                profile = response.json()

                if not self.check(
                    "Account role",
                    profile.get("role"),
                    expected_role
                ):
                    return

                print(
                    "Permission count:",
                    len(profile.get("permissions", []))
                )

                # ==============================
                # TEST PERMISSIONS
                # ==============================

                for (
                    endpoint,
                    admin_status,
                    user_status
                ) in TEST_CASES:

                    expected = (
                        admin_status
                        if expected_role == "admin"
                        else user_status
                    )

                    response = client.get(endpoint)

                    self.check(
                        endpoint,
                        response.status_code,
                        expected
                    )

                # ==============================
                # REFRESH TOKEN
                # ==============================

                response = client.post(
                    "/api/auth/refresh"
                )

                if self.check(
                    "Refresh access token",
                    response.status_code,
                    200
                ):

                    access_token = response.json()[
                        "access_token"
                    ]

                    client.headers["Authorization"] = (
                        f"Bearer {access_token}"
                    )

                    response = client.get(
                        "/api/auth/me"
                    )

                    self.check(
                        "Refreshed JWT validation",
                        response.status_code,
                        200
                    )

            finally:

                # ==============================
                # LOGOUT
                # ==============================

                response = client.post(
                    "/api/auth/logout"
                )

                self.check(
                    "Logout",
                    response.status_code,
                    200
                )

                # Keep the JWT intentionally to verify
                # that the revoked session is rejected.

                response = client.get(
                    "/api/auth/me"
                )

                self.check(
                    "Revoked session rejection",
                    response.status_code,
                    401
                )

    def run(self):

        print("=" * 70)

        print(
            "INDUSTRIAL IoT PLATFORM - RUNTIME RBAC TEST"
        )

        print("=" * 70)

        self.test_anonymous()

        self.test_role("admin")

        self.test_role("user")

        print("\n" + "=" * 70)

        print(f"Total tests : {self.passed + self.failed}")
        print(f"Passed      : {self.passed}")
        print(f"Failed      : {self.failed}")

        print("=" * 70)

        if self.failed == 0:

            print("RESULT: ALL RUNTIME RBAC TESTS PASSED")

        else:

            print("RESULT: RUNTIME RBAC TESTS FAILED")

        return self.failed == 0


if __name__ == "__main__":

    tester = RBACTester()

    try:

        passed = tester.run()

    except httpx.RequestError as error:

        print(
            f"Server communication failed: {error}"
        )

        raise SystemExit(1)

    raise SystemExit(0 if passed else 1)
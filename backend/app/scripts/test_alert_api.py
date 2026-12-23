from getpass import getpass
from uuid import uuid4

import httpx

from app.scripts.test_rbac import (
    RBACTester,
    BASE_URL,
    REQUEST_HEADERS,
)


class AlertAPITester(RBACTester):

    def __init__(self):

        super().__init__()

        self.device_id = str(uuid4())

        self.rule_id = str(uuid4())

        self.alert_id = str(uuid4())

        self.config_url = "/api/alerts/config"

        self.rule_url = (
            f"{self.config_url}/rules/{self.rule_id}"
        )

        self.acknowledge_url = (
            f"/api/alerts/{self.alert_id}/acknowledge"
        )

        self.rule_payload = {
            "device_id": self.device_id,
            "rule_name": "API Permission Test",
            "parameter": "voltage_l1",
            "condition": "above",
            "threshold": 253.0,
            "severity": "critical",
            "activation_delay": 5.0,
            "recovery_delay": 5.0,
            "hysteresis": 3.0,
            "enabled": False,
        }

        self.test_cases = self.build_test_cases()

    # ==========================================
    # BUILD TEST CASES
    # ==========================================

    def build_test_cases(self):

        # Method, endpoint, payload,
        # expected admin status,
        # expected standard user status.

        return [

            (
                "GET",
                "/api/alerts/active",
                None,
                200,
                200,
            ),

            (
                "GET",
                "/api/alerts/history",
                None,
                200,
                200,
            ),

            (
                "GET",
                "/api/alerts/summary",
                None,
                200,
                200,
            ),

            (
                "GET",
                "/api/alerts/rules",
                None,
                200,
                200,
            ),

            (
                "GET",
                f"{self.config_url}/meters",
                None,
                200,
                403,
            ),

            (
                "GET",
                (
                    f"{self.config_url}/meters/"
                    f"{self.device_id}/parameters"
                ),
                None,
                404,
                403,
            ),

            (
                "GET",
                f"{self.config_url}/rules",
                None,
                200,
                403,
            ),

            (
                "GET",
                self.rule_url,
                None,
                404,
                403,
            ),

            (
                "POST",
                f"{self.config_url}/rules",
                self.rule_payload,
                None,
                403,
            ),

            (
                "PATCH",
                self.rule_url,
                {"threshold": 255.0},
                404,
                403,
            ),

            (
                "PATCH",
                f"{self.rule_url}/status",
                {"enabled": False},
                404,
                403,
            ),

            (
                "DELETE",
                self.rule_url,
                None,
                404,
                403,
            ),

            (
                "POST",
                self.acknowledge_url,
                None,
                404,
                403,
            ),
        ]

    # ==========================================
    # SEND API REQUEST
    # ==========================================

    def request(
        self,
        client,
        method,
        endpoint,
        payload,
        expected,
    ):

        kwargs = {}

        if payload is not None:

            kwargs["json"] = payload

        response = client.request(
            method,
            endpoint,
            **kwargs,
        )

        passed = self.check(
            f"{method} {endpoint}",
            response.status_code,
            expected,
        )

        if not passed:

            print(
                "Unexpected response:",
                response.text[:500],
            )

        return response

    # ==========================================
    # ANONYMOUS ACCESS
    # ==========================================

    def test_anonymous(self):

        print("\n===== ANONYMOUS ALERT ACCESS =====")

        with httpx.Client(
            base_url=BASE_URL,
            headers=REQUEST_HEADERS,
            timeout=30,
        ) as client:

            for (
                method,
                endpoint,
                payload,
                _,
                _,
            ) in self.test_cases:

                self.request(
                    client,
                    method,
                    endpoint,
                    payload,
                    401,
                )

            response = client.get(
                "/api/alerts/active",
                headers={
                    "Authorization": "Bearer invalid-token"
                },
            )

            self.check(
                "Invalid JWT rejected",
                response.status_code,
                401,
            )

    # ==========================================
    # AUTHENTICATED ROLE TEST
    # ==========================================

    def test_role(self, expected_role):

        print(
            f"\n===== {expected_role.upper()} ALERT TEST ====="
        )

        username = input(
            "Username: "
        ).strip()

        password = getpass(
            "Password: "
        )

        with httpx.Client(
            base_url=BASE_URL,
            headers=REQUEST_HEADERS,
            timeout=30,
        ) as client:

            response = client.post(
                "/api/auth/login",
                json={
                    "username": username,
                    "password": password,
                },
            )

            del password

            if not self.check(
                "Login",
                response.status_code,
                200,
            ):

                return

            access_token = response.json()[
                "access_token"
            ]

            client.headers["Authorization"] = (
                f"Bearer {access_token}"
            )

            try:

                # Verify authenticated identity.

                response = client.get(
                    "/api/auth/me"
                )

                if not self.check(
                    "Current user profile",
                    response.status_code,
                    200,
                ):

                    return

                profile = response.json()

                if not self.check(
                    "Account role",
                    profile.get("role"),
                    expected_role,
                ):

                    return

                print(
                    "Authenticated user:",
                    profile.get("username"),
                )

                print(
                    "Permission count:",
                    len(
                        profile.get(
                            "permissions",
                            [],
                        )
                    ),
                )

                # Test all alert endpoints.

                for (
                    method,
                    endpoint,
                    payload,
                    admin_status,
                    user_status,
                ) in self.test_cases:

                    expected = (
                        admin_status
                        if expected_role == "admin"
                        else user_status
                    )

                    if expected is None:

                        print(
                            f"[SKIP] {method} {endpoint} "
                            "| Deferred to isolated DB test"
                        )

                        continue

                    self.request(
                        client,
                        method,
                        endpoint,
                        payload,
                        expected,
                    )

            finally:

                # Revoke authenticated session.

                response = client.post(
                    "/api/auth/logout"
                )

                self.check(
                    "Logout",
                    response.status_code,
                    200,
                )

                # Verify revoked JWT cannot access alerts.

                response = client.get(
                    "/api/alerts/active"
                )

                self.check(
                    "Revoked session cannot access alerts",
                    response.status_code,
                    401,
                )

    # ==========================================
    # RUN ALL TESTS
    # ==========================================

    def run(self):

        print("=" * 75)

        print(
            "INDUSTRIAL IoT PLATFORM"
        )

        print(
            "ALERT API - RUNTIME RBAC TEST"
        )

        print("=" * 75)

        self.test_anonymous()

        self.test_role("admin")

        self.test_role("user")

        total = self.passed + self.failed

        print("\n" + "=" * 75)

        print("ALERT API TEST SUMMARY")

        print(f"Total tests : {total}")

        print(f"Passed      : {self.passed}")

        print(f"Failed      : {self.failed}")

        print("=" * 75)

        success = (
            self.failed == 0
            and total == 49
        )

        if success:

            print(
                "RESULT: ALL ALERT RBAC TESTS PASSED"
            )

        else:

            print(
                "RESULT: ALERT RBAC TESTS FAILED "
                "OR INCOMPLETE"
            )

        return success


if __name__ == "__main__":

    tester = AlertAPITester()

    try:

        passed = tester.run()

    except httpx.RequestError as error:

        print(
            f"Server communication failed: {error}"
        )

        raise SystemExit(1)

    raise SystemExit(
        0 if passed else 1
    )
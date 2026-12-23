from getpass import getpass

import httpx


BASE_URL = "http://127.0.0.1:8000"


def main():

    username = input("Username: ").strip()
    password = getpass("Password: ")

    with httpx.Client(
        base_url=BASE_URL,
        timeout=30,
        headers={
            "Origin": BASE_URL,
            "X-CSRF-Protection": "1",
        },
    ) as client:

        print("\n===== LOGIN TEST =====")

        response = client.post(
            "/api/auth/login",
            json={
                "username": username,
                "password": password,
            },
        )

        del password

        print("Login status:", response.status_code)

        if response.status_code != 200:
            print("Login failed")
            return

        print("Login successful")

        print(
            "Refresh cookie received:",
            bool(client.cookies)
        )

        print("\n===== REFRESH TEST =====")

        response = client.post(
            "/api/auth/refresh"
        )

        print("Refresh status:", response.status_code)

        if response.status_code == 200:

            print("Refresh successful")

            token = response.json()["access_token"]

            response = client.get(
                "/api/auth/me",
                headers={
                    "Authorization": f"Bearer {token}"
                },
            )

            print(
                "New access token validation:",
                response.status_code
            )

        else:
            print("Refresh failed")

        print("\n===== LOGOUT TEST =====")

        try:
            response = client.post("/api/auth/logout")
            print("Logout status:", response.status_code)
        except httpx.RequestError as error:
            print("Logout connection error:", error)


if __name__ == "__main__":
    main()
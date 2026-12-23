
from pydantic import ValidationError

from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserRoleUpdate,
    UserPasswordReset,
)


passed = 0
failed = 0


def check(name, operation, should_pass=True):

    global passed, failed

    try:
        operation()
        accepted = True

    except ValidationError:
        accepted = False

    if accepted == should_pass:
        passed += 1
        print(f"[PASS] {name}")

    else:
        failed += 1
        print(f"[FAIL] {name}")


def main():

    print("=" * 60)
    print("USER MANAGEMENT SCHEMA TESTS")
    print("=" * 60)

    valid_user = {
        "username": "plant_operator",
        "email": "operator@example.com",
        "full_name": "Plant Operator",
        "password": "ExamplePassphrase123",
        "role": "user",
    }

    check(
        "Valid user creation",
        lambda: UserCreate(**valid_user),
    )

    check(
        "Invalid email rejection",
        lambda: UserCreate(
            **{**valid_user, "email": "invalid-email"}
        ),
        False,
    )

    check(
        "Short password rejection",
        lambda: UserCreate(
            **{**valid_user, "password": "123"}
        ),
        False,
    )

    check(
        "Invalid username rejection",
        lambda: UserCreate(
            **{**valid_user, "username": "bad user!"}
        ),
        False,
    )

    check(
        "Invalid role rejection",
        lambda: UserCreate(
            **{**valid_user, "role": "superadmin"}
        ),
        False,
    )

    check(
        "Unauthorized extra field rejection",
        lambda: UserCreate(
            **{**valid_user, "is_locked": False}
        ),
        False,
    )

    check(
        "Valid profile update",
        lambda: UserUpdate(
            full_name="Updated Operator"
        ),
    )

    check(
        "Empty update rejection",
        lambda: UserUpdate(),
        False,
    )

    check(
        "Null update rejection",
        lambda: UserUpdate(full_name=None),
        False,
    )

    check(
        "Profile privilege escalation rejection",
        lambda: UserUpdate(role="admin"),
        False,
    )

    check(
        "Valid role update",
        lambda: UserRoleUpdate(role="admin"),
    )

    check(
        "Invalid role update rejection",
        lambda: UserRoleUpdate(role="root"),
        False,
    )

    check(
        "Valid password reset",
        lambda: UserPasswordReset(
            new_password="NewExamplePassword123",
            confirm_password="NewExamplePassword123",
        ),
    )

    check(
        "Password mismatch rejection",
        lambda: UserPasswordReset(
            new_password="NewExamplePassword123",
            confirm_password="DifferentPassword123",
        ),
        False,
    )

    check(
        "Short reset password rejection",
        lambda: UserPasswordReset(
            new_password="short",
            confirm_password="short",
        ),
        False,
    )

    print("\n" + "=" * 60)
    print(f"Total tests : {passed + failed}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")
    print("=" * 60)

    if failed:
        print("RESULT: SCHEMA TESTS FAILED")
        raise SystemExit(1)

    print("RESULT: ALL SCHEMA TESTS PASSED")


if __name__ == "__main__":
    main()

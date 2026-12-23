import uuid

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_refresh_token
)


def main():

    # Test password hashing

    password = "ExampleTestPassword123!"

    hashed = hash_password(password)

    assert verify_password(password, hashed)

    assert not verify_password(
        "IncorrectPassword",
        hashed
    )

    print("Password hashing: PASSED")


    # Test JWT

    session_id = str(uuid.uuid4())

    access_token = create_access_token(
        user_id=1,
        session_id=session_id
    )

    decoded = decode_access_token(
        access_token
    )

    assert decoded["sub"] == "1"

    assert decoded["sid"] == session_id

    assert decoded["type"] == "access"

    print("JWT creation and validation: PASSED")


    # Test refresh token

    refresh_token = generate_refresh_token()

    token_hash = hash_refresh_token(
        refresh_token
    )

    assert len(token_hash) == 64

    assert refresh_token != token_hash

    assert refresh_token != generate_refresh_token()

    print("Refresh token generation: PASSED")

    print("Refresh token hashing: PASSED")

    print("\nAll security smoke tests passed.")


if __name__ == "__main__":

    main()
import warnings

from app.main import app


# ==========================================
# SECURITY AUDIT CONFIGURATION
# ==========================================

HTTP_METHODS = {
    "get",
    "post",
    "put",
    "patch",
    "delete",
    "head",
    "options",
    "trace",
}

JWT_SCHEME = "JWT Authentication"

EXPECTED_BUSINESS_ENDPOINTS = 58


PUBLIC_ROUTES = {
    ("GET", "/"),
    ("GET", "/api/health"),
}


SPECIAL_AUTH_ROUTES = {
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/refresh"),
    ("POST", "/api/auth/logout"),
}


AUTH_ONLY_ROUTES = {
    ("GET", "/api/auth/me"),
    ("POST", "/api/auth/logout-all"),
}


# ==========================================
# GENERATE OPENAPI SCHEMA
# ==========================================

def get_openapi_schema():

    app.openapi_schema = None

    with warnings.catch_warnings(record=True) as captured:

        warnings.simplefilter("always")

        schema = app.openapi()

    duplicate_warnings = [
        str(item.message)
        for item in captured
        if "Duplicate Operation ID" in str(item.message)
    ]

    return schema, duplicate_warnings


# ==========================================
# CHECK JWT SECURITY DECLARATION
# ==========================================

def has_jwt_security(operation, schema):

    security = operation.get(
        "security",
        schema.get("security", [])
    )

    if not security:
        return False

    # Every alternative must require JWT.
    # An empty alternative would allow anonymous access.

    return all(
        JWT_SCHEME in requirement
        for requirement in security
    )


# ==========================================
# AUDIT ROUTES
# ==========================================

def audit_routes():

    schema, duplicate_warnings = get_openapi_schema()

    counts = {
        "total": 0,
        "business": 0,
        "protected": 0,
        "public": 0,
        "special": 0,
        "auth_only": 0,
        "unprotected": 0,
    }

    discovered_routes = set()

    unprotected_routes = []

    print("\n" + "=" * 110)

    print("INDUSTRIAL IoT PLATFORM - API SECURITY AUDIT")

    print("=" * 110)

    print(
        f"{'METHOD':<10}"
        f"{'ENDPOINT':<65}"
        f"{'SECURITY STATUS'}"
    )

    print("-" * 110)

    for path, operations in schema.get("paths", {}).items():

        for method, operation in operations.items():

            if method.lower() not in HTTP_METHODS:
                continue

            method = method.upper()

            route_key = (method, path)

            discovered_routes.add(route_key)

            counts["total"] += 1

            is_business = (
                path.startswith("/api/")
                and not path.startswith("/api/auth/")
                and not path.startswith("/api/rbac-test/")
            )

            if is_business:
                counts["business"] += 1

            jwt_required = has_jwt_security(
                operation,
                schema
            )

            if route_key in PUBLIC_ROUTES:

                status = "PUBLIC"

                counts["public"] += 1

            elif route_key in SPECIAL_AUTH_ROUTES:

                status = "SPECIAL AUTH FLOW"

                counts["special"] += 1

            elif jwt_required:

                if route_key in AUTH_ONLY_ROUTES:

                    status = "AUTH ONLY"

                    counts["auth_only"] += 1

                else:

                    status = "JWT DECLARED"

                    counts["protected"] += 1

            else:

                status = "UNPROTECTED"

                counts["unprotected"] += 1

                unprotected_routes.append(
                    route_key
                )

            print(
                f"{method:<10}"
                f"{path:<65}"
                f"{status}"
            )

    # ======================================
    # CHECK EXPECTED ROUTES
    # ======================================

    expected_routes = (
        PUBLIC_ROUTES
        | SPECIAL_AUTH_ROUTES
        | AUTH_ONLY_ROUTES
    )

    missing_routes = (
        expected_routes - discovered_routes
    )

    security_scheme = (
        schema
        .get("components", {})
        .get("securitySchemes", {})
        .get(JWT_SCHEME, {})
    )

    valid_jwt_scheme = (
        security_scheme.get("type") == "http"
        and security_scheme.get("scheme", "").lower()
        == "bearer"
    )

    # ======================================
    # PRINT AUDIT SUMMARY
    # ======================================

    print("-" * 110)

    print(f"Total endpoints       : {counts['total']}")
    print(f"Business endpoints    : {counts['business']}")
    print(f"JWT declared          : {counts['protected']}")
    print(f"Public routes         : {counts['public']}")
    print(f"Special auth flows    : {counts['special']}")
    print(f"Authentication only   : {counts['auth_only']}")
    print(f"Unprotected routes    : {counts['unprotected']}")
    print(f"Duplicate warnings    : {len(duplicate_warnings)}")
    print(f"Missing known routes  : {len(missing_routes)}")
    print(f"Valid bearer scheme   : {valid_jwt_scheme}")

    print("=" * 110)

    # ======================================
    # REPORT PROBLEMS
    # ======================================

    if duplicate_warnings:

        print("\nDUPLICATE OPERATION WARNINGS:")

        for message in duplicate_warnings:
            print(f"  - {message}")

    if unprotected_routes:

        print("\nUNPROTECTED ENDPOINTS:")

        for method, path in unprotected_routes:
            print(f"  - {method} {path}")

    if missing_routes:

        print("\nMISSING EXPECTED ENDPOINTS:")

        for method, path in sorted(missing_routes):
            print(f"  - {method} {path}")

    insufficient_endpoints = (
        counts["business"]
        < EXPECTED_BUSINESS_ENDPOINTS
    )

    if insufficient_endpoints:

        print(
            "\nWARNING: Expected at least "
            f"{EXPECTED_BUSINESS_ENDPOINTS} "
            "business endpoints."
        )

    # ======================================
    # FINAL RESULT
    # ======================================

    failed = (
        counts["unprotected"] > 0
        or bool(duplicate_warnings)
        or bool(missing_routes)
        or insufficient_endpoints
        or not valid_jwt_scheme
    )

    if failed:

        print("\nRESULT: STRUCTURAL AUDIT FAILED")

    else:

        print("\nRESULT: STRUCTURAL AUDIT PASSED")

    print(
        "\nRuntime authentication and RBAC "
        "tests are still required."
    )

    print(
        "WebSocket and hidden OpenAPI routes "
        "are not covered by this audit."
    )

    return not failed


if __name__ == "__main__":

    passed = audit_routes()

    raise SystemExit(
        0 if passed else 1
    )
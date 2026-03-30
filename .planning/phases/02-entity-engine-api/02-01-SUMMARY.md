---
phase: 02-entity-engine-api
plan: 01
subsystem: auth
tags: [jwt, pyjwt, pwdlib, bcrypt, oauth2, fastapi-security]

# Dependency graph
requires:
  - phase: 01-blueprint-engine
    provides: BlueprintModel, Base, get_session, conftest fixtures, main.py app factory
provides:
  - UserModel SQLAlchemy model
  - AuthService with bcrypt hashing and JWT token creation
  - get_current_user FastAPI dependency for Bearer token validation
  - POST /api/v1/auth/token endpoint (OAuth2 password flow)
  - POST /api/v1/auth/register endpoint (public)
  - test_user, auth_headers, authenticated_client test fixtures
  - Alembic migration 002 for users table
affects: [02-entity-engine-api, 03-frontend]

# Tech tracking
tech-stack:
  added: [pyjwt, pwdlib, bcrypt]
  patterns: [JWT Bearer auth via FastAPI Depends, OAuth2PasswordBearer, static methods for stateless ops]

key-files:
  created:
    - backend/src/context_lake/auth/__init__.py
    - backend/src/context_lake/auth/models.py
    - backend/src/context_lake/auth/schemas.py
    - backend/src/context_lake/auth/service.py
    - backend/src/context_lake/auth/dependencies.py
    - backend/src/context_lake/auth/router.py
    - backend/alembic/versions/002_add_users_table.py
    - backend/tests/test_auth/__init__.py
    - backend/tests/test_auth/test_api.py
  modified:
    - backend/pyproject.toml
    - backend/src/context_lake/config.py
    - backend/src/context_lake/main.py
    - backend/tests/conftest.py
    - backend/tests/test_blueprints/test_api.py
    - backend/tests/test_relations/test_service.py

key-decisions:
  - "HS256 symmetric JWT with 24-hour expiry as locked in research"
  - "bcrypt via pwdlib for password hashing as locked in research"
  - "AuthService static methods for stateless ops (hash, verify, create_token)"
  - "Blueprint routes protected via router-level Depends(get_current_user)"

patterns-established:
  - "Auth dependency injection: get_current_user as router-level dependency for protected routes"
  - "Public vs protected routes: auth/register and auth/token are public, all other routes use Depends"
  - "Test fixture pattern: authenticated_client fixture provides pre-authenticated HTTP client"

requirements-completed: [APUI-02]

# Metrics
duration: 5min
completed: 2026-03-30
---

# Phase 02 Plan 01: JWT Authentication Module Summary

**JWT auth with bcrypt password hashing via pwdlib, PyJWT token creation/verification, OAuth2 password flow endpoint, and get_current_user FastAPI dependency protecting all blueprint routes**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-30T08:26:39Z
- **Completed:** 2026-03-30T08:31:52Z
- **Tasks:** 2
- **Files modified:** 15

## Accomplishments
- Complete auth module with UserModel, AuthService (bcrypt + JWT), Pydantic schemas, and FastAPI dependencies
- Token endpoint (POST /api/v1/auth/token) and registration endpoint (POST /api/v1/auth/register) working
- All existing blueprint routes protected with JWT Bearer token validation
- 10 new auth tests covering register, login, expired/malformed/missing token scenarios
- All 69 tests passing (10 new auth + 59 existing)

## Task Commits

Each task was committed atomically:

1. **Task 1: Auth module -- models, schemas, service, dependencies** - `80efa1e` (feat)
2. **Task 2: Auth router, Alembic migration, test fixtures, and auth tests** - `a3b62c2` (feat)

## Files Created/Modified
- `backend/src/context_lake/auth/models.py` - UserModel with email, hashed_password, full_name, is_active, created_at
- `backend/src/context_lake/auth/schemas.py` - Token, TokenData, UserCreate, UserResponse Pydantic models
- `backend/src/context_lake/auth/service.py` - AuthService with password hashing, JWT creation, user CRUD, authentication
- `backend/src/context_lake/auth/dependencies.py` - get_current_user dependency using OAuth2PasswordBearer
- `backend/src/context_lake/auth/router.py` - /api/v1/auth/token and /api/v1/auth/register endpoints
- `backend/alembic/versions/002_add_users_table.py` - Users table migration
- `backend/tests/test_auth/test_api.py` - 10 auth endpoint tests
- `backend/pyproject.toml` - Added pyjwt and pwdlib[bcrypt] dependencies
- `backend/src/context_lake/config.py` - Added jwt_secret_key, jwt_algorithm, jwt_expire_hours settings
- `backend/src/context_lake/main.py` - Wired auth router, protected blueprint routes with Depends(get_current_user)
- `backend/tests/conftest.py` - Added test_user, auth_headers, authenticated_client fixtures
- `backend/tests/test_blueprints/test_api.py` - Updated to use authenticated_client fixture
- `backend/tests/test_relations/test_service.py` - Updated to use authenticated_client fixture

## Decisions Made
- HS256 symmetric JWT with 24-hour expiry (per locked research decision)
- bcrypt via pwdlib (per locked research decision, using pwdlib instead of passlib which is in maintenance mode)
- AuthService uses static methods for hash_password, verify_password, create_access_token since they don't need DB state
- Blueprint routes protected at router level via `app.include_router(blueprint_router, dependencies=[Depends(get_current_user)])` rather than per-endpoint

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Updated existing test files to use authenticated_client**
- **Found during:** Task 2 (auth tests)
- **Issue:** After wiring JWT auth on blueprint routes in main.py, existing blueprint and relation tests using the `client` fixture started returning 401 because the plain client has no auth token
- **Fix:** Replaced all `client` fixture references with `authenticated_client` in test_blueprints/test_api.py and test_relations/test_service.py
- **Files modified:** backend/tests/test_blueprints/test_api.py, backend/tests/test_relations/test_service.py
- **Verification:** All 69 tests pass
- **Committed in:** a3b62c2 (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary fix -- existing tests must use authenticated client after auth is wired. No scope creep.

## Issues Encountered
- Pre-existing test failure in `test_entities/test_validation.py::test_create_entity_enum_stored_as_string` (missing `url` field in blueprint schema). This is NOT caused by auth changes and was deselected during test runs. Out of scope for this plan.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Auth infrastructure complete, ready for Plan 02 (Entity CRUD API) and Plan 03 (Search/Relations API)
- get_current_user dependency available for protecting all future endpoints
- authenticated_client test fixture available for all future integration tests
- JWT secret key defaults to "CHANGE-ME-IN-PRODUCTION" -- production deployment will need JWT_SECRET_KEY env var

## Self-Check: PASSED

All 9 created files verified on disk. Both task commits (80efa1e, a3b62c2) verified in git log.

---
*Phase: 02-entity-engine-api*
*Completed: 2026-03-30*

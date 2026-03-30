from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from context_lake.auth.schemas import Token, UserCreate, UserResponse
from context_lake.auth.service import AuthService, get_auth_service
from context_lake.exceptions import Conflict

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/token", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Authenticate user and return a JWT access token.

    Uses OAuth2 password flow: 'username' field contains the email address.
    """
    user = await auth_service.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = auth_service.create_access_token(data={"sub": user.email})
    return Token(access_token=access_token, token_type="bearer")


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    data: UserCreate,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Register a new user account.

    Public endpoint - no authentication required.
    """
    existing = await auth_service.get_user_by_email(data.email)
    if existing:
        raise Conflict(detail=f"User with email '{data.email}' already exists")
    return await auth_service.create_user(data)

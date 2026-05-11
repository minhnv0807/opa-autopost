from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.auth import CurrentUser, LoginRequest, TokenResponse
from app.utils.auth import create_access_token, get_current_user, verify_credentials

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    if not verify_credentials(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sai username hoặc password",
        )
    token = create_access_token(payload.username)
    return TokenResponse(access_token=token, username=payload.username)


@router.get("/me", response_model=CurrentUser)
def me(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    return user

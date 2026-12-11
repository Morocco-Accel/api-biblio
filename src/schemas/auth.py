from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class TokenResponse(BaseModel):
    # Access token: short-lived, sent as "Authorization: Bearer <access_token>".
    access_token: str
    # Refresh token: long-lived, only accepted by /auth/refresh and /auth/logout. Rotated on every refresh.
    refresh_token: str


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)

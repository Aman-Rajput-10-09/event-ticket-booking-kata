from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.domain.entities.user import UserRole

class RegisterRequest(BaseModel):
    email: EmailStr
    full_name : Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1)
    ]
    password : str = Field(min_length=8)

class LoginRequest(BaseModel):
    email : EmailStr
    password : str = Field(min_length=1)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    email: EmailStr
    full_name: str
    role: UserRole
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
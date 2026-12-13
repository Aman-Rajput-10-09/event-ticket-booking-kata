from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.application.use_cases.register_user import (
    RegisterUser,
    RegisterUserInput,
)
from app.application.use_cases.login_user import (
    LoginUser,
    LoginUserInput,
)
from app.presentation.dependencies.auth import (
    get_register_user_use_case,
    get_login_user_use_case,
)
from app.presentation.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse,
)

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    request: RegisterRequest,
    use_case: Annotated[
        RegisterUser, Depends(get_register_user_use_case)
    ],
) -> UserResponse:
    user = await use_case.execute(
        RegisterUserInput(
            email=request.email,
            full_name=request.full_name,
            password=request.password,
        )
    )

    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    request: LoginRequest,
    use_case: Annotated[
        LoginUser, Depends(get_login_user_use_case)
    ],
) -> TokenResponse:
    result = await use_case.execute(
        LoginUserInput(
            email=request.email,
            password=request.password,
        )
    )

    return TokenResponse(
        access_token=result.access_token,
        token_type=result.token_type,
    )
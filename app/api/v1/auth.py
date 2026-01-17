from typing import Dict, Any

from fastapi import APIRouter, Depends, status, Body, HTTPException
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationException
from app.core.security import get_current_user_id, verify_token_dependency, get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.auth import (
    UserRegister, UserLogin, TokenRefresh, ChangePassword,
    LoginResponse, RegisterResponse, Token,
    UserResponse, MessageResponse, LogoutResponse,
    ForgotPasswordRequest, VerifyResetCodeRequest,
    ResetPasswordRequest, PasswordResetResponse,
    DeleteAccountRequest, DeleteAccountResponse,
    VerifyEmailRequest, VerifyEmailResponse,
    ResendVerificationRequest, VerificationStatusResponse,
)
from app.schemas.profile import ProfileResponse
from app.services.auth_service import AuthService

router = APIRouter()


# ----------------------------------------------------------------------------
# Registro
# ----------------------------------------------------------------------------
@router.post("/register-simple")
async def register_simple(user_data: UserRegister, db: Session = Depends(get_db)):
    """🧪 Registro simple sin email para debug"""
    try:
        user = AuthService.register_user(db, user_data, auto_verify=True)
        profile = AuthService.get_user_profile(db, user.id)
        return {
            "success": True,
            "message": "Registro simple exitoso",
            "user": UserResponse.from_orm(user).dict(),
            "profile": ProfileResponse.from_orm(profile).dict() if profile else None,
        }
    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
            "message": "Error en registro simple",
        }


@router.post("/register-debug")
async def register_debug(user_data: dict):
    """🧪 Debug endpoint para registro"""
    return {
        "status": "✅ Endpoint recibiendo datos",
        "data_received": user_data,
        "email_service_available": True,
        "message": "Si ves esto, el problema no es CORS",
    }


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """🔐 Registrar nuevo usuario con verificación de email"""
    user, profile = await AuthService.register_with_verification(db, user_data)
    return RegisterResponse(
        user=UserResponse.from_orm(user),
        profile=ProfileResponse.from_orm(profile) if profile else None,
        message=f"Usuario {user.email} registrado. Revisa tu email para verificar tu cuenta.",
        verification_required=True,
        next_step="verify_email",
    )


# ----------------------------------------------------------------------------
# Login / Tokens
# ----------------------------------------------------------------------------
@router.post("/login", response_model=LoginResponse)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    try:
        return AuthService.login(db, user_data.email, user_data.password)
    except AuthenticationException as exc:
        raise HTTPException(status_code=401, detail={"error": True, "message": str(exc)})


@router.post("/refresh", response_model=Token)
async def refresh_token(token_data: TokenRefresh, db: Session = Depends(get_db)):
    try:
        return AuthService.refresh_access_token(db, token_data.refresh_token)
    except AuthenticationException as exc:
        raise HTTPException(status_code=401, detail={"error": True, "message": str(exc)})


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    user = AuthService.get_user_by_id(db, current_user_id)
    return UserResponse.from_orm(user)


@router.post("/logout", response_model=LogoutResponse)
async def logout(current_user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    user = AuthService.get_user_by_id(db, current_user_id)
    profile = AuthService.get_user_profile(db, current_user_id)
    AuthService.update_refresh_token(db, current_user_id, None)
    nombre_usuario = profile.nombre_completo if profile else user.email
    return LogoutResponse(
        message=f"Hasta luego, {nombre_usuario}. Sesión cerrada exitosamente",
        success=True,
        redirect_to="login",
        clear_session=True,
    )


@router.put("/change-password", response_model=MessageResponse)
async def change_password(
    password_data: ChangePassword,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        AuthService.change_password(db, current_user_id, password_data.current_password, password_data.new_password)
        return MessageResponse(message="Contraseña cambiada exitosamente", success=True)
    except AuthenticationException as exc:
        return MessageResponse(message=str(exc), success=False)


@router.get("/protected-test", response_model=MessageResponse)
async def protected_test(token_data: dict = Depends(verify_token_dependency)):
    return MessageResponse(message=f"¡Acceso autorizado! Token válido para usuario ID: {token_data.get('sub')}")


# ----------------------------------------------------------------------------
# Recuperación de contraseña
# ----------------------------------------------------------------------------
@router.post("/forgot-password-debug")
async def forgot_password_debug(request: dict = Body(...)):
    return {
        "status": "✅ Endpoint recibiendo datos",
        "data_received": request,
        "email_type": type(request.get("email")) if request.get("email") else None,
        "message": "Datos recibidos correctamente",
    }


@router.post("/forgot-password", response_model=PasswordResetResponse)
async def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    await AuthService.request_password_reset(db, request.email)
    return PasswordResetResponse(
        message="Si el email existe, recibirás un código de recuperación",
        next_step="verify_code",
    )


@router.post("/verify-reset-code", response_model=PasswordResetResponse)
async def verify_reset_code(request: VerifyResetCodeRequest, db: Session = Depends(get_db)):
    is_valid = AuthService.verify_reset_code(db, request.email, request.code)
    if is_valid:
        return PasswordResetResponse(message="Código válido. Puedes cambiar tu contraseña", next_step="reset_password")
    return PasswordResetResponse(message="Código inválido o expirado", success=False)


@router.post("/reset-password", response_model=PasswordResetResponse)
async def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    success = AuthService.reset_password_with_code(db, request.email, request.code, request.new_password)
    if success:
        return PasswordResetResponse(message="Contraseña cambiada exitosamente", next_step="login")
    return PasswordResetResponse(message="Error al cambiar contraseña. Código inválido", success=False)


# ----------------------------------------------------------------------------
# Eliminación de cuenta
# ----------------------------------------------------------------------------
@router.delete("/delete-account", response_model=DeleteAccountResponse)
async def delete_account(
    delete_request: DeleteAccountRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        user = AuthService.get_user_by_id(db, current_user_id)
        profile = AuthService.get_user_profile(db, current_user_id)
        user_name = profile.nombre_completo if profile else user.email
        AuthService.delete_user_account(db, current_user_id, delete_request.password)
        return DeleteAccountResponse(
            message=f"Cuenta de {user_name} eliminada permanentemente. Lamentamos que te vayas.",
            success=True,
            account_deleted=True,
            redirect_to="login",
        )
    except AuthenticationException as exc:
        raise HTTPException(status_code=400, detail={"error": True, "message": str(exc), "error_code": "AUTH_ERROR"})
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": True, "message": f"Error eliminando cuenta: {str(exc)}", "error_code": "INTERNAL_ERROR"},
        )


# ----------------------------------------------------------------------------
# FCM Tokens
# ----------------------------------------------------------------------------
@router.post("/register-fcm-token")
async def register_fcm_token(
    token_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AuthService.register_fcm_token(db, current_user, token_data)


@router.get("/my-fcm-tokens")
async def get_my_fcm_tokens(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AuthService.list_active_fcm_tokens(db, current_user)


# ----------------------------------------------------------------------------
# Verificación de email
# ----------------------------------------------------------------------------
@router.post("/verify-email", response_model=VerifyEmailResponse)
async def verify_email(request: VerifyEmailRequest, db: Session = Depends(get_db)):
    return AuthService.verify_email_code(db, request.email, request.code)


@router.post("/resend-verification", response_model=MessageResponse)
async def resend_verification_email(request: ResendVerificationRequest, db: Session = Depends(get_db)):
    return await AuthService.resend_verification(db, request.email)


@router.get("/verification-status/{email}", response_model=VerificationStatusResponse)
async def get_verification_status(email: str, db: Session = Depends(get_db)):
    resp = AuthService.verification_status(db, email)
    has_pending_code = False
    can_resend = True
    if resp.user_data and isinstance(resp.user_data, dict):
        has_pending_code = resp.user_data.get("has_pending_code", False)
        can_resend = resp.user_data.get("can_resend", True)
    return VerificationStatusResponse(
        email=email,
        is_verified=resp.verified,
        verification_sent=has_pending_code,
        can_resend=can_resend,
        message=resp.message,
    )

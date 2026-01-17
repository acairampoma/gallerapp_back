import logging
import random
import string
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any, List

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationException, ValidationException
from app.core.security import SecurityService
from app.models.fcm_token import FCMToken
from app.models.password_reset_token import PasswordResetToken
from app.models.profile import Profile
from app.models.user import User
from app.schemas.auth import UserRegister, LoginResponse, Token, UserResponse, PasswordResetResponse, VerifyEmailResponse, MessageResponse
from app.schemas.profile import ProfileResponse
from app.services.email_service import email_service

logger = logging.getLogger(__name__)


class AuthService:
    """Servicio de autenticación y orquestación de flujos Auth."""

    # -------------------------------------------------------------------------
    # Registro y login
    # -------------------------------------------------------------------------
    @staticmethod
    def register_user(db: Session, user_data: UserRegister, auto_verify: bool = True) -> User:
        """Registrar usuario y perfil; permite indicar si queda verificado."""
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise ValidationException("El email ya está registrado")

        hashed_password = SecurityService.get_password_hash(user_data.password)
        db_user = User(
            email=user_data.email,
            password_hash=hashed_password,
            is_verified=auto_verify,
        )
        db.add(db_user)
        db.flush()  # obtener ID

        db_profile = Profile(
            user_id=db_user.id,
            nombre_completo=user_data.nombre_completo,
            telefono=user_data.telefono,
            nombre_galpon=user_data.nombre_galpon,
            ciudad=user_data.ciudad,
            ubigeo=user_data.ubigeo,
        )
        db.add(db_profile)
        db.commit()
        db.refresh(db_user)
        return db_user

    @staticmethod
    async def register_with_verification(db: Session, user_data: UserRegister) -> Tuple[User, Optional[Profile]]:
        """Registrar usuario no verificado y enviar código de verificación."""
        user = AuthService.register_user(db, user_data, auto_verify=False)

        verification_code = email_service.generate_verification_code()
        expires_at = datetime.utcnow() + timedelta(minutes=15)
        user.email_verification_code = verification_code
        user.email_verification_expires = expires_at
        user.is_verified = False
        db.commit()

        profile = AuthService.get_user_profile(db, user.id)
        user_name = profile.nombre_completo if profile else user.email.split('@')[0]

        try:
            await email_service.send_verification_email(
                email=user.email,
                name=user_name,
                verification_code=verification_code,
            )
            logger.info("Verification email sent to %s", user.email)
        except Exception as exc:
            logger.error("Error sending verification email: %s", exc)
        return user, profile

    @staticmethod
    def authenticate_user(db: Session, email: str, password: str) -> User:
        user = db.query(User).filter(User.email == email).first()
        if not user or not SecurityService.verify_password(password, user.password_hash):
            raise AuthenticationException("Credenciales inválidas")
        if not user.is_active:
            raise AuthenticationException("Usuario inactivo")
        user.last_login = datetime.utcnow()
        db.commit()
        return user

    @staticmethod
    def login(db: Session, email: str, password: str) -> LoginResponse:
        user = AuthService.authenticate_user(db, email, password)
        profile = AuthService.get_user_profile(db, user.id)

        if not user.is_verified:
            return LoginResponse(
                user=UserResponse.from_orm(user),
                profile=None,
                token=None,
                message="Debes verificar tu email antes de iniciar sesión. Revisa tu bandeja de entrada.",
                login_success=False,
                redirect_to="verify_email",
            )

        access_token = SecurityService.create_access_token(data={"sub": str(user.id)})
        refresh_token = SecurityService.create_refresh_token(data={"sub": str(user.id)})
        AuthService.update_refresh_token(db, user.id, refresh_token)

        token_response = Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        )
        return LoginResponse(
            user=UserResponse.from_orm(user),
            profile=ProfileResponse.from_orm(profile) if profile else None,
            token=token_response,
            message=f"Bienvenido {profile.nombre_completo if profile else user.email}",
            login_success=True,
            redirect_to="home",
        )

    @staticmethod
    def refresh_access_token(db: Session, refresh_token: str) -> Token:
        payload = SecurityService.verify_token(refresh_token, "refresh")
        user_id = int(payload.get("sub"))
        AuthService.verify_refresh_token(db, refresh_token)
        access_token = SecurityService.create_access_token(data={"sub": str(user_id)})
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        )

    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> User:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise AuthenticationException("Usuario no encontrado")
        return user

    @staticmethod
    def get_user_profile(db: Session, user_id: int) -> Optional[Profile]:
        return db.query(Profile).filter(Profile.user_id == user_id).first()

    @staticmethod
    def update_refresh_token(db: Session, user_id: int, refresh_token: Optional[str]) -> None:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.refresh_token = refresh_token
            db.commit()

    @staticmethod
    def verify_refresh_token(db: Session, refresh_token: str) -> User:
        user = db.query(User).filter(User.refresh_token == refresh_token).first()
        if not user:
            raise AuthenticationException("Refresh token inválido")
        return user

    @staticmethod
    def change_password(db: Session, user_id: int, current_password: str, new_password: str) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise AuthenticationException("Usuario no encontrado")
        if not SecurityService.verify_password(current_password, user.password_hash):
            raise AuthenticationException("Contraseña actual incorrecta")
        user.password_hash = SecurityService.get_password_hash(new_password)
        db.commit()
        return True

    # -------------------------------------------------------------------------
    # Recuperación de contraseña
    # -------------------------------------------------------------------------
    @staticmethod
    def generate_reset_code() -> str:
        return "".join(random.choices(string.digits, k=6))

    @staticmethod
    async def request_password_reset(db: Session, email: str) -> bool:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return True  # no revelar existencia

        code = AuthService.generate_reset_code()
        expires_at = datetime.utcnow() + timedelta(minutes=15)

        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used == False,
        ).update({"used": True})

        reset_token = PasswordResetToken(
            user_id=user.id,
            email=user.email,
            token=code,
            expires_at=expires_at,
        )
        db.add(reset_token)
        db.commit()

        profile = AuthService.get_user_profile(db, user.id)
        user_name = profile.nombre_completo if profile else None
        try:
            await email_service.send_password_reset_code(
                email=user.email,
                name=user_name,
                reset_code=code,
            )
            logger.info("Password reset email sent to %s", user.email)
        except Exception as exc:
            logger.error("Error sending password reset email: %s", exc)
        return True

    @staticmethod
    def verify_reset_code(db: Session, email: str, code: str) -> bool:
        token = db.query(PasswordResetToken).filter(
            PasswordResetToken.email == email,
            PasswordResetToken.token == code,
            PasswordResetToken.used == False,
            PasswordResetToken.expires_at > datetime.utcnow(),
        ).first()
        return token is not None

    @staticmethod
    def reset_password_with_code(db: Session, email: str, code: str, new_password: str) -> bool:
        token = db.query(PasswordResetToken).filter(
            PasswordResetToken.email == email,
            PasswordResetToken.token == code,
            PasswordResetToken.used == False,
            PasswordResetToken.expires_at > datetime.utcnow(),
        ).first()
        if not token:
            return False

        user = db.query(User).filter(User.id == token.user_id).first()
        if not user:
            return False

        user.password_hash = SecurityService.get_password_hash(new_password)
        token.used = True
        user.refresh_token = None  # forzar re-login
        db.commit()
        return True

    # -------------------------------------------------------------------------
    # Eliminación de cuenta
    # -------------------------------------------------------------------------
    @staticmethod
    def delete_user_account(db: Session, user_id: int, password: str) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise AuthenticationException("Usuario no encontrado")
        if not user.is_active:
            raise AuthenticationException("La cuenta ya está desactivada")
        if not SecurityService.verify_password(password, user.password_hash):
            raise AuthenticationException("Contraseña incorrecta")

        user.is_active = False
        user.updated_at = datetime.utcnow()
        user.refresh_token = None
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used == False,
        ).update({"used": True})
        db.commit()
        logger.info("Cuenta desactivada (soft delete) para user_id=%s", user_id)
        return True

    # -------------------------------------------------------------------------
    # Verificación de email
    # -------------------------------------------------------------------------
    @staticmethod
    def verify_email_code(db: Session, email: str, code: str) -> VerifyEmailResponse:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return VerifyEmailResponse(
                success=False,
                message="Email no encontrado",
                verified=False,
                next_step="register",
            )

        if user.is_verified:
            return VerifyEmailResponse(
                success=True,
                message="Email ya verificado anteriormente",
                verified=True,
                next_step="login",
            )

        if user.email_verification_code != code or not user.email_verification_expires or user.email_verification_expires < datetime.utcnow():
            user.email_verification_attempts += 1
            if user.email_verification_attempts >= 5:
                user.email_verification_code = None
                user.email_verification_expires = None
                db.commit()
                return VerifyEmailResponse(
                    success=False,
                    message="Demasiados intentos fallidos. Solicita un nuevo código.",
                    verified=False,
                    next_step="resend",
                )
            db.commit()
            return VerifyEmailResponse(
                success=False,
                message=f"Código inválido o expirado. Intento {user.email_verification_attempts}/5",
                verified=False,
                next_step="verify",
            )

        user.is_verified = True
        user.email_verification_code = None
        user.email_verification_expires = None
        user.email_verification_attempts = 0
        db.commit()
        return VerifyEmailResponse(
            success=True,
            message="¡Email verificado exitosamente! Ya puedes iniciar sesión.",
            verified=True,
            next_step="login",
            user_data={"email": user.email, "is_verified": user.is_verified},
        )

    @staticmethod
    async def resend_verification(db: Session, email: str) -> MessageResponse:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return MessageResponse(success=False, message="Email no encontrado")
        if user.is_verified:
            return MessageResponse(success=True, message="Este email ya está verificado")

        # Throttle simple: permitir reenvío si no hay código vigente o pocos intentos
        has_pending_code = (
            user.email_verification_code
            and user.email_verification_expires
            and user.email_verification_expires > datetime.utcnow()
        )
        if has_pending_code and user.email_verification_attempts < 3:
            time_until_resend = (user.email_verification_expires - datetime.utcnow()).seconds
            if time_until_resend > 120:
                return MessageResponse(
                    success=False,
                    message=f"Debes esperar {time_until_resend // 60} minutos para reenviar",
                )

        new_code = email_service.generate_verification_code()
        expires_at = datetime.utcnow() + timedelta(minutes=15)
        user.email_verification_code = new_code
        user.email_verification_expires = expires_at
        user.email_verification_attempts = 0
        db.commit()

        profile = AuthService.get_user_profile(db, user.id)
        user_name = profile.nombre_completo if profile else user.email.split("@")[0]
        await email_service.send_verification_email(
            email=user.email,
            name=user_name,
            verification_code=new_code,
        )
        return MessageResponse(success=True, message="Nuevo código de verificación enviado a tu email")

    @staticmethod
    def verification_status(db: Session, email: str) -> VerifyEmailResponse:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            return VerifyEmailResponse(
                success=False,
                message="Email no encontrado",
                verified=False,
                next_step="register",
            )

        has_pending_code = (
            user.email_verification_code
            and user.email_verification_expires
            and user.email_verification_expires > datetime.utcnow()
        )
        can_resend = not has_pending_code or user.email_verification_attempts < 3
        return VerifyEmailResponse(
            success=True,
            message="Email verificado" if user.is_verified else "Email pendiente de verificación",
            verified=user.is_verified,
            next_step="login" if user.is_verified else "verify",
            user_data={"can_resend": can_resend, "has_pending_code": has_pending_code},
        )

    # -------------------------------------------------------------------------
    # FCM Tokens
    # -------------------------------------------------------------------------
    @staticmethod
    def register_fcm_token(db: Session, current_user: User, token_data: Dict[str, Any]) -> Dict[str, Any]:
        fcm_token = token_data.get("fcm_token")
        platform = token_data.get("platform", "android")
        device_info = token_data.get("device_info", "")
        if not fcm_token:
            return {"success": False, "message": "fcm_token es requerido"}

        existing_token = db.query(FCMToken).filter(FCMToken.fcm_token == fcm_token).first()
        if existing_token:
            existing_token.user_id = current_user.id
            existing_token.platform = platform
            existing_token.device_info = device_info
            existing_token.is_active = True
            existing_token.updated_at = datetime.now()
            db.commit()
            return {
                "success": True,
                "message": "Token FCM actualizado exitosamente",
                "token_id": existing_token.id,
                "action": "updated",
            }

        db.query(FCMToken).filter(
            FCMToken.user_id == current_user.id,
            FCMToken.platform == platform,
        ).update({"is_active": False, "updated_at": datetime.now()})

        new_token = FCMToken(
            user_id=current_user.id,
            fcm_token=fcm_token,
            platform=platform,
            device_info=device_info,
            is_active=True,
        )
        db.add(new_token)
        db.commit()
        db.refresh(new_token)
        return {
            "success": True,
            "message": "Token FCM registrado exitosamente",
            "token_id": new_token.id,
            "action": "created",
        }

    @staticmethod
    def list_active_fcm_tokens(db: Session, current_user: User) -> Dict[str, Any]:
        tokens: List[FCMToken] = db.query(FCMToken).filter(
            FCMToken.user_id == current_user.id,
            FCMToken.is_active == True,
        ).all()
        return {
            "success": True,
            "user_id": current_user.id,
            "email": current_user.email,
            "tokens": [
                {
                    "id": t.id,
                    "token_preview": (t.fcm_token[:20] + "...") if t.fcm_token else "",
                    "platform": t.platform,
                    "device_info": t.device_info,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                    "updated_at": t.updated_at.isoformat() if t.updated_at else None,
                }
                for t in tokens
            ],
            "total_tokens": len(tokens),
        }

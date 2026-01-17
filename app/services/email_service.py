"""
📧 Servicio de Email con SendGrid o SMTP
Sistema Gallístico - Verificación de cuenta y notificaciones
"""
from typing import Optional, Dict, Any
import logging
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, From, To, Subject, PlainTextContent, HtmlContent
from app.core.config import settings
import random
import string
import smtplib
import socket
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr, make_msgid
from datetime import datetime
import time

logger = logging.getLogger(__name__)

class EmailService:
    """Servicio de email con SendGrid o SMTP para Sistema Gallístico"""
    
    def __init__(self):
        """Inicializar cliente de email"""
        self.use_smtp = settings.USE_SMTP
        self.smtp_timeout = 30  # Timeout de 30 segundos
        self.smtp_retry_attempts = 3  # 3 intentos
        self.smtp_retry_delay = 2  # 2 segundos entre intentos
        
        if self.use_smtp:
            # Usar SMTP propio
            try:
                self.smtp_host = settings.SMTP_HOST
                self.smtp_port = settings.SMTP_PORT
                self.smtp_user = settings.SMTP_USER
                self.smtp_password = settings.SMTP_PASSWORD
                self.from_email = settings.SMTP_FROM_EMAIL
                self.from_name = settings.SMTP_FROM_NAME
                
                logger.info(f"🔧 [SMTP] Configurado con servidor: {self.smtp_host}:{self.smtp_port}")
                logger.info(f"📧 [SMTP] Usuario: {self.smtp_user}")
                logger.info(f"📧 [SMTP] From Email: {self.from_email}")
                logger.info(f"⏱️ [SMTP] Timeout: {self.smtp_timeout}s, Reintentos: {self.smtp_retry_attempts}")
                self.sendgrid = True  # Flag para compatibilidad
                
            except Exception as e:
                logger.error(f"❌ [SMTP] Error en configuración: {e}")
                self.sendgrid = None
        else:
            # Usar SendGrid (fallback)
            try:
                logger.info(f"🔧 [SENDGRID] Inicializando con API Key: {settings.SENDGRID_API_KEY[:10]}...")
                logger.info(f"📧 [SENDGRID] From Email: {settings.SENDGRID_FROM_EMAIL}")
                logger.info(f"👤 [SENDGRID] From Name: {settings.SENDGRID_FROM_NAME}")
                
                if not settings.SENDGRID_API_KEY or settings.SENDGRID_API_KEY == "":
                    logger.error("❌ [SENDGRID] API Key está vacía!")
                    self.sendgrid = None
                    return
                
                self.sendgrid = SendGridAPIClient(api_key=settings.SENDGRID_API_KEY)
                self.from_email = settings.SENDGRID_FROM_EMAIL
                self.from_name = settings.SENDGRID_FROM_NAME
                logger.info("✅ [SENDGRID] Inicializado correctamente")
            except Exception as e:
                logger.error(f"❌ [SENDGRID] Error inicializando: {e}")
                logger.exception(e)
                self.sendgrid = None
    
    def generate_verification_code(self) -> str:
        """Generar código de verificación de 6 dígitos"""
        return ''.join(random.choices(string.digits, k=6))
    
    def _is_outlook_email(self, email: str) -> bool:
        """Detectar si es un correo de Outlook/Hotmail/Live"""
        outlook_domains = ['outlook.com', 'hotmail.com', 'live.com', 'msn.com']
        domain = email.split('@')[-1].lower()
        return domain in outlook_domains
    
    def _add_email_headers(self, msg: MIMEMultipart, to_email: str) -> None:
        """Agregar headers de autenticación y seguridad para mejor deliverability"""
        # Message-ID único
        msg['Message-ID'] = make_msgid(domain=self.from_email.split('@')[-1])
        
        # Headers de autenticación
        msg['X-Mailer'] = 'Casta de Gallos v1.0'
        msg['X-Priority'] = '1'  # Alta prioridad
        msg['Importance'] = 'high'
        
        # Reply-To
        msg['Reply-To'] = self.from_email
        
        # List-Unsubscribe (requerido por Outlook)
        msg['List-Unsubscribe'] = f'<mailto:{self.from_email}?subject=unsubscribe>'
        
        # Date header
        msg['Date'] = datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S +0000')
        
        # Detectar Outlook y agregar headers específicos
        if self._is_outlook_email(to_email):
            logger.info(f"📧 [OUTLOOK] Detectado correo Outlook: {to_email}")
            msg['X-MS-Exchange-Organization-SCL'] = '-1'  # Bypass spam filter
            msg['X-MS-Exchange-Organization-AuthSource'] = self.smtp_host
            msg['X-MS-Exchange-Organization-AuthAs'] = 'Internal'
    
    def _send_smtp_with_retry(self, msg: MIMEMultipart, to_email: str) -> Dict[str, Any]:
        """Enviar email con reintentos y manejo de errores detallado"""
        last_error = None
        
        for attempt in range(1, self.smtp_retry_attempts + 1):
            try:
                logger.info(f"📤 [SMTP] Intento {attempt}/{self.smtp_retry_attempts} enviando a {to_email}")
                
                # Crear conexión SMTP con timeout
                with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=self.smtp_timeout) as server:
                    # Habilitar debug para ver comunicación SMTP
                    server.set_debuglevel(0)  # Cambiar a 1 para debug completo
                    
                    # STARTTLS para encriptación
                    logger.info(f"🔐 [SMTP] Iniciando STARTTLS...")
                    server.starttls()
                    
                    # Login
                    logger.info(f"🔑 [SMTP] Autenticando como {self.smtp_user}...")
                    server.login(self.smtp_user, self.smtp_password)
                    
                    # Enviar mensaje
                    logger.info(f"📨 [SMTP] Enviando mensaje...")
                    result = server.send_message(msg)
                    
                    logger.info(f"✅ [SMTP] Email enviado exitosamente a {to_email}")
                    logger.info(f"📊 [SMTP] Resultado: {result}")
                    
                    return {
                        "success": True,
                        "message": "Código de verificación enviado correctamente",
                        "email": to_email,
                        "status_code": 200,
                        "attempt": attempt
                    }
                    
            except smtplib.SMTPAuthenticationError as e:
                logger.error(f"❌ [SMTP] Error de autenticación: {e}")
                last_error = f"Error de autenticación SMTP: {str(e)}"
                break  # No reintentar en errores de autenticación
                
            except smtplib.SMTPRecipientsRefused as e:
                logger.error(f"❌ [SMTP] Destinatario rechazado: {e}")
                last_error = f"Destinatario rechazado: {str(e)}"
                break  # No reintentar si el destinatario es rechazado
                
            except smtplib.SMTPSenderRefused as e:
                logger.error(f"❌ [SMTP] Remitente rechazado: {e}")
                last_error = f"Remitente rechazado: {str(e)}"
                break
                
            except smtplib.SMTPDataError as e:
                logger.error(f"❌ [SMTP] Error de datos: {e}")
                last_error = f"Error de datos SMTP: {str(e)}"
                if attempt < self.smtp_retry_attempts:
                    logger.info(f"⏳ [SMTP] Reintentando en {self.smtp_retry_delay}s...")
                    time.sleep(self.smtp_retry_delay)
                    continue
                    
            except socket.timeout:
                logger.error(f"❌ [SMTP] Timeout de conexión")
                last_error = "Timeout de conexión SMTP"
                if attempt < self.smtp_retry_attempts:
                    logger.info(f"⏳ [SMTP] Reintentando en {self.smtp_retry_delay}s...")
                    time.sleep(self.smtp_retry_delay)
                    continue
                    
            except socket.gaierror as e:
                logger.error(f"❌ [SMTP] Error de DNS/Red: {e}")
                last_error = f"Error de conexión: {str(e)}"
                break
                
            except Exception as e:
                logger.error(f"❌ [SMTP] Error inesperado: {e}")
                logger.exception(e)
                last_error = f"Error inesperado: {str(e)}"
                if attempt < self.smtp_retry_attempts:
                    logger.info(f"⏳ [SMTP] Reintentando en {self.smtp_retry_delay}s...")
                    time.sleep(self.smtp_retry_delay)
                    continue
        
        # Si llegamos aquí, todos los intentos fallaron
        return {
            "success": False,
            "message": last_error or "Error enviando email",
            "email": to_email
        }
    
    async def send_verification_email(
        self, 
        email: str, 
        name: str, 
        verification_code: str
    ) -> Dict[str, Any]:
        """
        Enviar email de verificación de cuenta
        
        Args:
            email: Email del usuario
            name: Nombre del usuario
            verification_code: Código de verificación de 6 dígitos
        
        Returns:
            Dict con success, message, etc.
        """
        if not self.sendgrid:
            logger.error("❌ Servicio de email no disponible")
            return {
                "success": False,
                "message": "Servicio de email no disponible"
            }
        
        try:
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f7fa; margin: 0; padding: 20px; }}
                    .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 15px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.1); }}
                    .header {{ background: linear-gradient(135deg, #2c5530 0%, #4CAF50 100%); color: white; padding: 40px 20px; text-align: center; }}
                    .header h1 {{ margin: 0; font-size: 28px; }}
                    .header p {{ margin: 10px 0 0 0; opacity: 0.9; }}
                    .content {{ padding: 40px 30px; }}
                    .content h2 {{ color: #333; margin-top: 0; }}
                    .code-box {{ background: linear-gradient(135deg, #2c5530 0%, #4CAF50 100%); border-radius: 12px; padding: 25px; text-align: center; margin: 30px 0; box-shadow: 0 5px 15px rgba(44, 85, 48, 0.3); }}
                    .code {{ font-size: 36px; font-weight: bold; color: white; letter-spacing: 8px; font-family: 'Courier New', monospace; }}
                    .info-box {{ background: #f8f9fa; border-left: 4px solid #2c5530; padding: 15px 20px; margin: 20px 0; border-radius: 5px; }}
                    .info-box p {{ margin: 5px 0; color: #555; }}
                    .warning {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px 20px; margin: 20px 0; border-radius: 5px; }}
                    .warning p {{ margin: 5px 0; color: #856404; }}
                    .footer {{ background: #f8f9fa; padding: 25px; text-align: center; color: #6c757d; font-size: 13px; }}
                    .footer p {{ margin: 5px 0; }}
                    .btn {{ display: inline-block; background: linear-gradient(135deg, #2c5530 0%, #4CAF50 100%); color: white; padding: 12px 30px; text-decoration: none; border-radius: 25px; margin: 20px 0; font-weight: bold; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🐓 Casta de Gallos</h1>
                        <p>Verificación de Cuenta</p>
                    </div>
                    <div class="content">
                        <h2>¡Hola {name}! 👋</h2>
                        <p>Gracias por registrarte en <strong>Casta de Gallos</strong>. Para activar tu cuenta, necesitamos verificar tu correo electrónico.</p>
                        
                        <div class="info-box">
                            <p><strong>📧 Email registrado:</strong> {email}</p>
                        </div>
                        
                        <p><strong>Ingresa el siguiente código de verificación:</strong></p>
                        
                        <div class="code-box">
                            <div class="code">{verification_code}</div>
                        </div>
                        
                        <div class="warning">
                            <p><strong>⏰ Este código es válido por 15 minutos.</strong></p>
                            <p>Si no solicitaste este registro, puedes ignorar este mensaje.</p>
                        </div>
                        
                        <p><strong>¿Qué podrás hacer una vez verificada tu cuenta?</strong></p>
                        <ul>
                            <li>🐓 Gestionar tu gallos y pedigrí</li>
                            <li>🥊 Organizar peleas y eventos</li>
                            <li>🛒 Comprar y vender en el marketplace</li>
                            <li>📊 Ver reportes y estadísticas</li>
                            <li>🔔 Recibir notificaciones importantes</li>
                        </ul>
                    </div>
                    <div class="footer">
                        <p><strong>Casta de Gallos</strong></p>
                        <p>Tu plataforma profesional de gestión gallística</p>
                        <p style="margin-top: 15px; font-size: 11px;">Este es un correo automático, por favor no responder.</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            logger.info(f"📤 [EMAIL] Enviando código de verificación a {email}")
            logger.info(f"   🔐 Código: {verification_code}")
            logger.info(f"   📧 From: {self.from_email} ({self.from_name})")
            
            # Enviar según el método configurado
            if self.use_smtp:
                # Enviar con SMTP
                msg = MIMEMultipart('alternative')
                
                # SUBJECT SIN EMOJIS para mejor compatibilidad con Outlook
                msg['Subject'] = f"Codigo de Verificacion: {verification_code} - Casta de Gallos"
                
                # From con formato correcto
                msg['From'] = formataddr((self.from_name, self.from_email))
                msg['To'] = email
                
                # Agregar headers de autenticación
                self._add_email_headers(msg, email)
                
                # Texto plano primero (fallback)
                part1 = MIMEText(
                    f"Tu codigo de verificacion es: {verification_code}. Valido por 15 minutos.",
                    'plain',
                    'utf-8'
                )
                
                # HTML después
                part2 = MIMEText(html_content, 'html', 'utf-8')
                
                msg.attach(part1)
                msg.attach(part2)
                
                # Enviar con reintentos
                return self._send_smtp_with_retry(msg, email)
            else:
                # Enviar con SendGrid (fallback)
                message = Mail(
                    from_email=From(self.from_email, self.from_name),
                    to_emails=To(email),
                    subject=Subject(f"🔐 Código de Verificación: {verification_code} - Casta de Gallos"),
                    plain_text_content=PlainTextContent(f"Tu código de verificación es: {verification_code}. Válido por 15 minutos."),
                    html_content=HtmlContent(html_content)
                )
                
                response = self.sendgrid.send(message)
                
                logger.info(f"✅ [SENDGRID] Respuesta - Status: {response.status_code}")
                logger.info(f"   📨 Email enviado exitosamente a {email}")
                
                if response.status_code == 202:
                    return {
                        "success": True,
                        "message": "Código de verificación enviado correctamente",
                        "email": email,
                        "status_code": 200
                    }
                else:
                    return {
                        "success": False,
                        "message": f"Error enviando email: {response.status_code}",
                        "email": email
                    }
            
        except Exception as e:
            logger.error(f"❌ [EMAIL] Error enviando verificación: {str(e)}")
            return {
                "success": False,
                "message": f"Error enviando email: {str(e)}",
                "email": email
            }
    
    async def send_password_reset_code(
        self, 
        email: str, 
        name: str, 
        reset_code: str
    ) -> Dict[str, Any]:
        """
        Enviar código de recuperación de contraseña
        
        Args:
            email: Email del usuario
            name: Nombre del usuario
            reset_code: Código de recuperación de 6 dígitos
        
        Returns:
            Dict con success, message, etc.
        """
        if not self.sendgrid:
            logger.error("❌ Servicio de email no disponible")
            return {
                "success": False,
                "message": "Servicio de email no disponible"
            }
        
        try:
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f7fa; margin: 0; padding: 20px; }}
                    .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 15px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.1); }}
                    .header {{ background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; padding: 40px 20px; text-align: center; }}
                    .content {{ padding: 40px 30px; }}
                    .code-box {{ background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); border-radius: 12px; padding: 25px; text-align: center; margin: 30px 0; box-shadow: 0 5px 15px rgba(240, 147, 251, 0.3); }}
                    .code {{ font-size: 36px; font-weight: bold; color: white; letter-spacing: 8px; font-family: 'Courier New', monospace; }}
                    .warning {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px 20px; margin: 20px 0; border-radius: 5px; }}
                    .footer {{ background: #f8f9fa; padding: 25px; text-align: center; color: #6c757d; font-size: 13px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🔐 Recuperación de Contraseña</h1>
                        <p>Casta de Gallos</p>
                    </div>
                    <div class="content">
                        <h2>Hola {name},</h2>
                        <p>Recibimos una solicitud para restablecer tu contraseña en <strong>Casta de Gallos</strong>. Usa el siguiente código:</p>
                        
                        <div class="code-box">
                            <div class="code">{reset_code}</div>
                        </div>
                        
                        <div class="warning">
                            <p><strong>⏰ Este código es válido por 15 minutos.</strong></p>
                            <p>Si no solicitaste este cambio, ignora este mensaje y tu contraseña permanecerá sin cambios.</p>
                        </div>
                    </div>
                    <div class="footer">
                        <p><strong>Casta de Gallos</strong></p>
                        <p>Este es un correo automático, por favor no responder.</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            logger.info(f"📤 [EMAIL] Enviando código de recuperación a {email}")
            logger.info(f"   🔐 Código: {reset_code}")
            
            # Enviar según el método configurado
            if self.use_smtp:
                # Enviar con SMTP
                msg = MIMEMultipart('alternative')
                
                # SUBJECT SIN EMOJIS para mejor compatibilidad con Outlook
                msg['Subject'] = f"Codigo de Recuperacion: {reset_code} - Casta de Gallos"
                
                # From con formato correcto
                msg['From'] = formataddr((self.from_name, self.from_email))
                msg['To'] = email
                
                # Agregar headers de autenticación
                self._add_email_headers(msg, email)
                
                # Texto plano primero (fallback)
                part1 = MIMEText(
                    f"Tu codigo de recuperacion es: {reset_code}. Valido por 15 minutos.",
                    'plain',
                    'utf-8'
                )
                
                # HTML después
                part2 = MIMEText(html_content, 'html', 'utf-8')
                
                msg.attach(part1)
                msg.attach(part2)
                
                # Enviar con reintentos
                return self._send_smtp_with_retry(msg, email)
            else:
                # Enviar con SendGrid (fallback)
                message = Mail(
                    from_email=From(self.from_email, self.from_name),
                    to_emails=To(email),
                    subject=Subject(f"🔐 Código de Recuperación: {reset_code} - Casta de Gallos"),
                    plain_text_content=PlainTextContent(f"Tu código de recuperación es: {reset_code}. Válido por 15 minutos."),
                    html_content=HtmlContent(html_content)
                )
                
                response = self.sendgrid.send(message)
                
                logger.info(f"✅ [SENDGRID] Código de recuperación enviado a {email}")
                
                return {
                    "success": True,
                    "message": "Código de recuperación enviado",
                    "email": email
                }
            
        except Exception as e:
            logger.error(f"❌ [EMAIL] Error enviando recuperación: {str(e)}")
            return {
                "success": False,
                "message": f"Error enviando email: {str(e)}",
                "email": email
            }

    # Alias para compatibilidad con el sistema existente
    async def send_password_reset_email(self, email: str, name: str, reset_code: str):
        """Alias para send_password_reset_code"""
        return await self.send_password_reset_code(email, name, reset_code)

    def send_welcome_email(self, to_email: str, user_name: str) -> bool:
        """Enviar email de bienvenida"""
        # TODO: Implementar cuando sea necesario
        pass
    
    def send_vaccine_reminder(self, to_email: str, gallo_name: str, vaccine_name: str, due_date: str) -> bool:
        """Enviar recordatorio de vacuna"""
        # TODO: Implementar cuando sea necesario  
        pass


# 🔥 INSTANCIA GLOBAL DEL SERVICIO
email_service = EmailService()
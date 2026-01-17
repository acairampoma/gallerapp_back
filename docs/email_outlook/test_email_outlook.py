"""
🧪 Script de Prueba para Envío de Correos a Outlook
Ejecutar: python test_email_outlook.py
"""
import asyncio
import sys
import os

# Agregar el directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.email_service import email_service
from app.core.config import settings

async def test_email_to_outlook():
    """Probar envío de email a Outlook"""
    
    print("\n" + "="*60)
    print("🧪 TEST DE ENVÍO DE EMAIL A OUTLOOK")
    print("="*60)
    
    # Configuración actual
    print("\n📋 CONFIGURACIÓN ACTUAL:")
    print(f"   USE_SMTP: {settings.USE_SMTP}")
    print(f"   SMTP_HOST: {settings.SMTP_HOST}")
    print(f"   SMTP_PORT: {settings.SMTP_PORT}")
    print(f"   SMTP_USER: {settings.SMTP_USER}")
    print(f"   SMTP_FROM: {settings.SMTP_FROM_EMAIL}")
    
    # Email de prueba
    test_email = input("\n📧 Ingresa el email de Outlook para probar: ").strip()
    
    if not test_email:
        print("❌ Email vacío. Abortando.")
        return
    
    # Detectar si es Outlook
    is_outlook = email_service._is_outlook_email(test_email)
    print(f"\n🔍 ¿Es correo Outlook? {'✅ SÍ' if is_outlook else '❌ NO'}")
    
    # Generar código de verificación
    verification_code = email_service.generate_verification_code()
    print(f"🔐 Código generado: {verification_code}")
    
    # Enviar email
    print(f"\n📤 Enviando email a {test_email}...")
    print("⏳ Esperando respuesta del servidor SMTP...\n")
    
    try:
        result = await email_service.send_verification_email(
            email=test_email,
            name="Usuario de Prueba",
            verification_code=verification_code
        )
        
        print("\n" + "="*60)
        print("📊 RESULTADO DEL ENVÍO:")
        print("="*60)
        print(f"   Success: {result.get('success')}")
        print(f"   Message: {result.get('message')}")
        print(f"   Email: {result.get('email')}")
        print(f"   Status Code: {result.get('status_code')}")
        
        if result.get('attempt'):
            print(f"   Intentos: {result.get('attempt')}")
        
        if result.get('success'):
            print("\n✅ EMAIL ENVIADO EXITOSAMENTE")
            print(f"\n📬 Revisa la bandeja de entrada de: {test_email}")
            print("   Si no aparece, revisa la carpeta de SPAM")
        else:
            print("\n❌ ERROR ENVIANDO EMAIL")
            print(f"   Razón: {result.get('message')}")
            
    except Exception as e:
        print(f"\n❌ EXCEPCIÓN DURANTE EL ENVÍO:")
        print(f"   {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*60)

async def test_multiple_providers():
    """Probar envío a múltiples proveedores"""
    
    print("\n" + "="*60)
    print("🧪 TEST DE MÚLTIPLES PROVEEDORES")
    print("="*60)
    
    test_emails = {
        "Gmail": "test@gmail.com",
        "Outlook": "test@outlook.com",
        "Hotmail": "test@hotmail.com",
        "Yahoo": "test@yahoo.com"
    }
    
    print("\n📋 Proveedores a probar:")
    for provider, email in test_emails.items():
        is_outlook = email_service._is_outlook_email(email)
        print(f"   {provider}: {email} {'[OUTLOOK]' if is_outlook else ''}")
    
    print("\n⚠️  NOTA: Estos son emails de ejemplo.")
    print("   Para probar realmente, ingresa emails válidos.\n")

def show_dns_checklist():
    """Mostrar checklist de configuración DNS"""
    
    print("\n" + "="*60)
    print("📋 CHECKLIST DE CONFIGURACIÓN DNS")
    print("="*60)
    
    dns_records = [
        ("SPF", "TXT", "@", "v=spf1 ip4:TU_IP mx ~all"),
        ("DKIM", "TXT", "mail._domainkey", "v=DKIM1; k=rsa; p=..."),
        ("DMARC", "TXT", "_dmarc", "v=DMARC1; p=quarantine; rua=mailto:sistemas@jsinnovatech.com"),
        ("MX", "MX", "@", "mail.jsinnovatech.com (prioridad 10)"),
        ("A", "A", "mail", "TU_IP_SERVIDOR"),
        ("PTR", "PTR", "TU_IP", "mail.jsinnovatech.com")
    ]
    
    print("\n⚠️  IMPORTANTE: Debes configurar estos registros DNS:\n")
    
    for name, record_type, host, value in dns_records:
        print(f"   ✓ {name}")
        print(f"      Tipo: {record_type}")
        print(f"      Host: {host}")
        print(f"      Valor: {value}")
        print()
    
    print("📖 Ver OUTLOOK_EMAIL_FIX.md para instrucciones completas")
    print("="*60)

def main():
    """Menú principal"""
    
    print("\n" + "="*60)
    print("🐓 CASTA DE GALLOS - TEST DE EMAIL")
    print("="*60)
    
    print("\nOpciones:")
    print("1. Probar envío a un email específico")
    print("2. Ver proveedores detectados como Outlook")
    print("3. Ver checklist de configuración DNS")
    print("4. Salir")
    
    opcion = input("\nSelecciona una opción (1-4): ").strip()
    
    if opcion == "1":
        asyncio.run(test_email_to_outlook())
    elif opcion == "2":
        asyncio.run(test_multiple_providers())
    elif opcion == "3":
        show_dns_checklist()
    elif opcion == "4":
        print("\n👋 Hasta luego!")
        return
    else:
        print("\n❌ Opción inválida")
        return
    
    # Preguntar si quiere continuar
    continuar = input("\n¿Ejecutar otra prueba? (s/n): ").strip().lower()
    if continuar == 's':
        main()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Prueba cancelada por el usuario")
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()

# 🔍 Script de Verificación de Configuración DNS (PowerShell)
# Para correos a Outlook/Hotmail/Live
# Ejecutar: .\verificar_dns.ps1

$DOMAIN = "jsinnovatech.com"
$MAIL_SUBDOMAIN = "mail.$DOMAIN"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "🔍 VERIFICACIÓN DNS - $DOMAIN" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

function Check-DnsRecord {
    param(
        [string]$Type,
        [string]$Query,
        [string]$Description
    )
    
    Write-Host "📋 Verificando $Description..." -ForegroundColor Yellow
    
    try {
        $result = Resolve-DnsName -Name $Query -Type $Type -ErrorAction Stop
        Write-Host "✅ ENCONTRADO" -ForegroundColor Green
        $result | Format-List
        return $true
    }
    catch {
        Write-Host "❌ NO ENCONTRADO" -ForegroundColor Red
        Write-Host "   Query: $Query (tipo: $Type)" -ForegroundColor Gray
        return $false
    }
    Write-Host ""
}

# 1. Verificar SPF
Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "1️⃣  REGISTRO SPF" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Check-DnsRecord -Type "TXT" -Query $DOMAIN -Description "SPF Record"
Write-Host ""
Write-Host "✅ Debe contener: v=spf1 ip4:TU_IP mx ~all" -ForegroundColor Gray
Write-Host ""

# 2. Verificar DKIM
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "2️⃣  REGISTRO DKIM" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Check-DnsRecord -Type "TXT" -Query "mail._domainkey.$DOMAIN" -Description "DKIM Record"
Write-Host ""
Write-Host "✅ Debe contener: v=DKIM1; k=rsa; p=..." -ForegroundColor Gray
Write-Host ""

# 3. Verificar DMARC
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "3️⃣  REGISTRO DMARC" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Check-DnsRecord -Type "TXT" -Query "_dmarc.$DOMAIN" -Description "DMARC Record"
Write-Host ""
Write-Host "✅ Debe contener: v=DMARC1; p=quarantine; rua=mailto:..." -ForegroundColor Gray
Write-Host ""

# 4. Verificar MX
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "4️⃣  REGISTRO MX" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Check-DnsRecord -Type "MX" -Query $DOMAIN -Description "MX Record"
Write-Host ""
Write-Host "✅ Debe apuntar a: mail.jsinnovatech.com" -ForegroundColor Gray
Write-Host ""

# 5. Verificar A Record para mail
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "5️⃣  REGISTRO A (mail subdomain)" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Check-DnsRecord -Type "A" -Query $MAIL_SUBDOMAIN -Description "A Record for mail"
Write-Host ""
Write-Host "✅ Debe apuntar a: IP del servidor SMTP" -ForegroundColor Gray
Write-Host ""

# 6. Verificar PTR (Reverse DNS)
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "6️⃣  REGISTRO PTR (Reverse DNS)" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
$server_ip = Read-Host "⚠️  Ingresa la IP de tu servidor SMTP"

if ($server_ip) {
    Write-Host "📋 Verificando PTR para $server_ip..." -ForegroundColor Yellow
    
    try {
        $ptr_result = Resolve-DnsName -Name $server_ip -Type PTR -ErrorAction Stop
        
        if ($ptr_result.NameHost -like "*$MAIL_SUBDOMAIN*") {
            Write-Host "✅ PTR CONFIGURADO CORRECTAMENTE" -ForegroundColor Green
            $ptr_result | Format-List
        }
        else {
            Write-Host "❌ PTR NO CONFIGURADO O INCORRECTO" -ForegroundColor Red
            $ptr_result | Format-List
            Write-Host ""
            Write-Host "⚠️  Debes configurar PTR con tu proveedor de hosting/VPS" -ForegroundColor Yellow
        }
    }
    catch {
        Write-Host "❌ NO SE PUDO RESOLVER PTR" -ForegroundColor Red
        Write-Host "⚠️  Debes configurar PTR con tu proveedor de hosting/VPS" -ForegroundColor Yellow
    }
}
else {
    Write-Host "⏭️  Verificación PTR omitida" -ForegroundColor Yellow
}
Write-Host ""

# Resumen
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "📊 RESUMEN" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Para que los correos lleguen a Outlook, TODOS los registros" -ForegroundColor White
Write-Host "deben estar configurados correctamente." -ForegroundColor White
Write-Host ""
Write-Host "🔗 Herramientas útiles:" -ForegroundColor Yellow
Write-Host "   • Mail Tester: https://www.mail-tester.com/" -ForegroundColor Gray
Write-Host "   • MXToolbox: https://mxtoolbox.com/SuperTool.aspx" -ForegroundColor Gray
Write-Host "   • Google Admin Toolbox: https://toolbox.googleapps.com/apps/checkmx/" -ForegroundColor Gray
Write-Host ""
Write-Host "📖 Ver OUTLOOK_EMAIL_FIX.md para instrucciones completas" -ForegroundColor Yellow
Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan

# Pausa final
Write-Host ""
Read-Host "Presiona Enter para salir"

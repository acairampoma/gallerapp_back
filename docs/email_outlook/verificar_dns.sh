#!/bin/bash

# 🔍 Script de Verificación de Configuración DNS
# Para correos a Outlook/Hotmail/Live
# Ejecutar: bash verificar_dns.sh

DOMAIN="jsinnovatech.com"
MAIL_SUBDOMAIN="mail.$DOMAIN"

echo "=========================================="
echo "🔍 VERIFICACIÓN DNS - $DOMAIN"
echo "=========================================="
echo ""

# Colores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Función para verificar registro
check_record() {
    local type=$1
    local query=$2
    local description=$3
    
    echo "📋 Verificando $description..."
    result=$(nslookup -type=$type $query 2>&1)
    
    if echo "$result" | grep -q "can't find"; then
        echo -e "${RED}❌ NO ENCONTRADO${NC}"
        echo "   Query: $query (tipo: $type)"
        return 1
    else
        echo -e "${GREEN}✅ ENCONTRADO${NC}"
        echo "$result" | grep -v "Server:" | grep -v "Address:" | head -5
        return 0
    fi
    echo ""
}

# 1. Verificar SPF
echo ""
echo "=========================================="
echo "1️⃣  REGISTRO SPF"
echo "=========================================="
check_record "txt" "$DOMAIN" "SPF Record"
echo ""
echo "✅ Debe contener: v=spf1 ip4:TU_IP mx ~all"
echo ""

# 2. Verificar DKIM
echo "=========================================="
echo "2️⃣  REGISTRO DKIM"
echo "=========================================="
check_record "txt" "mail._domainkey.$DOMAIN" "DKIM Record"
echo ""
echo "✅ Debe contener: v=DKIM1; k=rsa; p=..."
echo ""

# 3. Verificar DMARC
echo "=========================================="
echo "3️⃣  REGISTRO DMARC"
echo "=========================================="
check_record "txt" "_dmarc.$DOMAIN" "DMARC Record"
echo ""
echo "✅ Debe contener: v=DMARC1; p=quarantine; rua=mailto:..."
echo ""

# 4. Verificar MX
echo "=========================================="
echo "4️⃣  REGISTRO MX"
echo "=========================================="
check_record "mx" "$DOMAIN" "MX Record"
echo ""
echo "✅ Debe apuntar a: mail.jsinnovatech.com"
echo ""

# 5. Verificar A Record para mail
echo "=========================================="
echo "5️⃣  REGISTRO A (mail subdomain)"
echo "=========================================="
check_record "a" "$MAIL_SUBDOMAIN" "A Record for mail"
echo ""
echo "✅ Debe apuntar a: IP del servidor SMTP"
echo ""

# 6. Verificar PTR (Reverse DNS)
echo "=========================================="
echo "6️⃣  REGISTRO PTR (Reverse DNS)"
echo "=========================================="
echo "⚠️  Ingresa la IP de tu servidor SMTP:"
read -p "IP: " server_ip

if [ -n "$server_ip" ]; then
    echo "📋 Verificando PTR para $server_ip..."
    ptr_result=$(nslookup $server_ip 2>&1)
    
    if echo "$ptr_result" | grep -q "$MAIL_SUBDOMAIN"; then
        echo -e "${GREEN}✅ PTR CONFIGURADO CORRECTAMENTE${NC}"
        echo "$ptr_result"
    else
        echo -e "${RED}❌ PTR NO CONFIGURADO O INCORRECTO${NC}"
        echo "$ptr_result"
        echo ""
        echo "⚠️  Debes configurar PTR con tu proveedor de hosting/VPS"
    fi
else
    echo -e "${YELLOW}⏭️  Verificación PTR omitida${NC}"
fi
echo ""

# Resumen
echo "=========================================="
echo "📊 RESUMEN"
echo "=========================================="
echo ""
echo "Para que los correos lleguen a Outlook, TODOS los registros"
echo "deben estar configurados correctamente."
echo ""
echo "🔗 Herramientas útiles:"
echo "   • Mail Tester: https://www.mail-tester.com/"
echo "   • MXToolbox: https://mxtoolbox.com/SuperTool.aspx"
echo "   • Google Admin Toolbox: https://toolbox.googleapps.com/apps/checkmx/"
echo ""
echo "📖 Ver OUTLOOK_EMAIL_FIX.md para instrucciones completas"
echo ""
echo "=========================================="

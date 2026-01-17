# 🌐 CONFIGURACIÓN DNS PARA CORREOS OUTLOOK

## 📋 REGISTROS DNS REQUERIDOS

Debes agregar estos **6 registros DNS** en tu panel de administración de dominio `jsinnovatech.com`:

---

### **1. REGISTRO SPF (TXT)**

```
Tipo:     TXT
Host:     @
Valor:    v=spf1 ip4:TU_IP_SERVIDOR mx ~all
TTL:      3600
```

**Ejemplo con IP real:**
```
v=spf1 ip4:45.79.123.45 mx ~all
```

**¿Qué hace?** Autoriza tu servidor para enviar correos desde tu dominio.

---

### **2. REGISTRO DKIM (TXT)**

```
Tipo:     TXT
Host:     mail._domainkey
Valor:    v=DKIM1; k=rsa; p=TU_CLAVE_PUBLICA_AQUI
TTL:      3600
```

**¿Qué hace?** Firma digitalmente tus correos para verificar autenticidad.

**NOTA:** Primero debes generar la clave en tu servidor (ver sección "Generar DKIM").

---

### **3. REGISTRO DMARC (TXT)**

```
Tipo:     TXT
Host:     _dmarc
Valor:    v=DMARC1; p=none; rua=mailto:sistemas@jsinnovatech.com
TTL:      3600
```

**¿Qué hace?** Define política de autenticación y recibe reportes de fallos.

**IMPORTANTE:** Empieza con `p=none` (solo monitoreo) por 1-2 semanas. Después cambia a:
- `p=quarantine` → Envía correos fallidos a spam
- `p=reject` → Rechaza correos fallidos (más seguro)

**Políticas disponibles:**
```
v=DMARC1; p=none; rua=mailto:sistemas@jsinnovatech.com        ← EMPEZAR AQUÍ
v=DMARC1; p=quarantine; rua=mailto:sistemas@jsinnovatech.com  ← Después de 1-2 semanas
v=DMARC1; p=reject; rua=mailto:sistemas@jsinnovatech.com      ← Máxima seguridad
```

---

### **4. REGISTRO MX (Mail Exchange)**

```
Tipo:       MX
Host:       @
Valor:      mail.jsinnovatech.com
Prioridad:  10
TTL:        3600
```

**¿Qué hace?** Indica qué servidor maneja los correos de tu dominio.

---

### **5. REGISTRO A (para mail subdomain)**

```
Tipo:     A
Host:     mail
Valor:    TU_IP_SERVIDOR
TTL:      3600
```

**Ejemplo:**
```
Tipo:     A
Host:     mail
Valor:    45.79.123.45
TTL:      3600
```

**¿Qué hace?** Apunta el subdominio `mail.jsinnovatech.com` a tu servidor.

---

### **6. REGISTRO PTR (Reverse DNS)**

```
IP:       TU_IP_SERVIDOR
PTR:      mail.jsinnovatech.com
```

**¿Qué hace?** Verifica que tu IP corresponde a tu dominio.

**⚠️ IMPORTANTE:** Este registro se configura con tu **proveedor de hosting/VPS**, NO en tu panel DNS.

---

## 🔧 GENERAR CLAVE DKIM EN TU SERVIDOR

Antes de agregar el registro DKIM en DNS, debes generar la clave en tu servidor:

### **Paso 1: Conectar al servidor**
```bash
ssh usuario@mail.jsinnovatech.com
```

### **Paso 2: Instalar OpenDKIM**
```bash
sudo apt-get update
sudo apt-get install opendkim opendkim-tools -y
```

### **Paso 3: Generar claves DKIM**
```bash
sudo mkdir -p /etc/opendkim/keys/jsinnovatech.com
cd /etc/opendkim/keys/jsinnovatech.com
sudo opendkim-genkey -t -s mail -d jsinnovatech.com
```

### **Paso 4: Ver la clave pública**
```bash
sudo cat mail.txt
```

**Salida esperada:**
```
mail._domainkey IN TXT "v=DKIM1; k=rsa; p=MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQC..."
```

### **Paso 5: Copiar el valor de `p=`**
Copia todo el texto después de `p=` (la clave pública) y úsalo en el registro DNS DKIM.

### **Paso 6: Configurar OpenDKIM**
```bash
sudo nano /etc/opendkim.conf
```

Agregar/modificar estas líneas:
```
Domain                  jsinnovatech.com
KeyFile                 /etc/opendkim/keys/jsinnovatech.com/mail.private
Selector                mail
```

### **Paso 7: Reiniciar servicio**
```bash
sudo systemctl restart opendkim
sudo systemctl enable opendkim
```

---

## 📝 RESUMEN DE VALORES A REEMPLAZAR

Antes de agregar los registros DNS, reemplaza estos valores:

| Placeholder | Descripción | Ejemplo |
|-------------|-------------|---------|
| `TU_IP_SERVIDOR` | IP pública de tu servidor SMTP | `45.79.123.45` |
| `TU_CLAVE_PUBLICA_AQUI` | Clave pública generada con OpenDKIM | `MIGfMA0GCSqGSIb3...` |

---

## ✅ VERIFICAR CONFIGURACIÓN

### **Verificar SPF:**
```bash
nslookup -type=txt jsinnovatech.com
```

### **Verificar DKIM:**
```bash
nslookup -type=txt mail._domainkey.jsinnovatech.com
```

### **Verificar DMARC:**
```bash
nslookup -type=txt _dmarc.jsinnovatech.com
```

### **Verificar MX:**
```bash
nslookup -type=mx jsinnovatech.com
```

### **Verificar A:**
```bash
nslookup mail.jsinnovatech.com
```

### **Verificar PTR:**
```bash
nslookup TU_IP_SERVIDOR
```

---

## ⏰ TIEMPO DE PROPAGACIÓN

- **DNS normal:** 1-4 horas
- **DNS completo:** 24-48 horas
- **Recomendación:** Esperar 24 horas antes de probar

---

## 🧪 PROBAR CONFIGURACIÓN

Después de 24 horas, probar con:

### **1. Mail Tester**
```
https://www.mail-tester.com/
```
- Envía un correo de prueba
- Debe dar score **8+/10**

### **2. MXToolbox**
```
https://mxtoolbox.com/SuperTool.aspx
```
- Verifica todos los registros DNS
- Revisa si estás en blacklists

---

## 📞 CONTACTAR PROVEEDOR DE HOSTING

Para configurar el **registro PTR**, contacta a tu proveedor de hosting/VPS y proporciona:

```
IP del servidor: TU_IP_SERVIDOR
PTR deseado: mail.jsinnovatech.com
```

Proveedores comunes:
- **DigitalOcean:** Panel → Networking → PTR
- **AWS:** Formulario de solicitud PTR
- **Linode:** Panel → Reverse DNS
- **Vultr:** Panel → Settings → IPv4 → Reverse DNS

---

## ✅ CHECKLIST

- [ ] Registro SPF agregado
- [ ] OpenDKIM instalado en servidor
- [ ] Clave DKIM generada
- [ ] Registro DKIM agregado
- [ ] Registro DMARC agregado
- [ ] Registro MX agregado
- [ ] Registro A agregado
- [ ] Registro PTR solicitado al proveedor
- [ ] Esperado 24 horas para propagación
- [ ] Verificado con nslookup
- [ ] Probado con Mail Tester (score 8+)
- [ ] Probado con correo Outlook real

---

## 🎯 RESULTADO ESPERADO

Después de configurar todo:

✅ Correos llegan a Gmail  
✅ Correos llegan a Outlook/Hotmail/Live  
✅ Correos NO van a spam  
✅ Score 8+/10 en Mail Tester  

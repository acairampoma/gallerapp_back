# 📋 ÍNDICE DE DOCUMENTACIÓN - GalloApp Backend

## 📁 Estructura Completa

```
docs/
├── README.md                           # 📚 Guía principal de documentación
├── INDICE.md                           # 📋 Este archivo - Índice completo
├── incidentes/                         # 🚨 Registro de incidentes
│   ├── INCIDENTE_CORS_SQLALCHEMY_2025-11-13.md  # Último incidente crítico
│   ├── TEST_NOTIFICATIONS.md           # 📧 Issues con notificaciones
│   └── PLANTILLA_INCIDENTE.md          # 📝 Plantilla para nuevos incidentes
├── api/                                # 📡 Documentación de APIs
│   ├── API_MARKETPLACE_CURLS.md        # 🛒 Ejemplos Marketplace
│   ├── API_PELEAS_EVENTO.md            # 🥊 API de peleas de evento
│   └── API_PELEAS_EVENTO_CURLS.md      # 🥊 Ejemplos peleas de evento
├── email_outlook/                      # 📧 Fix correos Outlook/Hotmail
│   ├── README.md                       # 📋 Índice de archivos email
│   ├── CONFIGURACION_DNS.md            # ⭐ Guía DNS (EMPEZAR AQUÍ)
│   ├── RESUMEN_FIX_OUTLOOK.md          # 📊 Resumen ejecutivo
│   ├── OUTLOOK_EMAIL_FIX.md            # 📖 Documentación técnica
│   ├── README_FIX_OUTLOOK.txt          # 📄 Índice completo
│   ├── test_email_outlook.py           # 🧪 Script de prueba
│   ├── test_smtp_manual.py             # 🧪 Prueba SMTP manual
│   ├── verificar_dns.ps1               # 🔍 Verificación DNS (Windows)
│   └── verificar_dns.sh                # 🔍 Verificación DNS (Linux/Mac)
└── deployments/                        # 🚀 Guías de deployment
    ├── API_MARKETPLACE_RAILWAY.md      # 🛒 Deploy Marketplace en Railway
    └── RAILWAY_ENV_VARIABLES.txt       # 🔧 Variables de entorno Railway
```

---

## 🚨 Incidentes Críticos Recientes

### **[2025-11-20] FIX Correos Outlook/Hotmail**
- **Estado:** ✅ CÓDIGO IMPLEMENTADO / ⚠️ DNS PENDIENTE
- **Impacto:** Alto (usuarios Outlook no reciben verificación)
- **Solución:** Headers autenticación + Configuración DNS
- **Carpeta:** `email_outlook/` - Ver `CONFIGURACION_DNS.md`

### **[2025-11-13] INCIDENTE CORS + SQLAlchemy**
- **Estado:** ✅ RESUELTO
- **Impacto:** Alto (autenticación bloqueada)
- **Solución:** Parche temporal + configuración CORS
- **Archivo:** `incidentes/INCIDENTE_CORS_SQLALCHEMY_2025-11-13.md`

---

## 📡 Documentación de APIs

### **Endpoints Principales**
| Categoría | Endpoint | Documentación |
|-----------|----------|---------------|
| 🔐 Auth | `/auth/*` | Ver en código fuente |
| 🐓 Gallos | `/api/v1/gallos/*` | Ver en código fuente |
| 👤 Perfiles | `/profiles/*` | Ver en código fuente |
| 🛒 Marketplace | `/api/v1/marketplace/*` | `api/API_MARKETPLACE_CURLS.md` |
| 🥊 Peleas Evento | `/api/v1/peleas-evento/*` | `api/API_PELEAS_EVENTO.md` |

### **Ejemplos de Uso**
- **Marketplace:** `api/API_MARKETPLACE_CURLS.md`
- **Peleas de Evento:** `api/API_PELEAS_EVENTO_CURLS.md`

---

## 🚀 Guías de Deployment

### **Railway PaaS**
- **Configuración:** `deployments/API_MARKETPLACE_RAILWAY.md`
- **Variables de Entorno:** `deployments/RAILWAY_ENV_VARIABLES.txt`

### **Procedimientos**
1. **Deploy Principal:** Push a main branch → Auto-deploy en Railway
2. **Variables:** Configurar en Railway dashboard
3. **Health Check:** `/health` endpoint

---

## 📝 Procedimientos de Documentación

### **Para Nuevo Incidente**
1. Copiar `incidentes/PLANTILLA_INCIDENTE.md`
2. Renombrar con formato: `INCIDENTE_[TIPO]_YYYY-MM-DD.md`
3. Completar todas las secciones
4. Actualizar este índice

### **Para Nueva API**
1. Crear archivo en `api/` con formato: `API_[NOMBRE].md`
2. Incluir: descripción, endpoints, ejemplos, errores comunes
3. Actualizar tabla de APIs en este índice

### **Para Nuevo Deployment**
1. Crear archivo en `deployments/` con formato: `[PLATAFORMA]_[SERVICIO].md`
2. Incluir: requisitos, configuración, pasos, troubleshooting
3. Actualizar sección de deployments en este índice

---

## 🔍 Búsqueda Rápida

### **Por Tipo de Error**
- **CORS:** Ver incidente 2025-11-13
- **SQLAlchemy:** Ver incidente 2025-11-13
- **Autenticación:** Ver incidente 2025-11-13
- **Correos Outlook:** Ver `email_outlook/CONFIGURACION_DNS.md`
- **Notificaciones:** Ver `TEST_NOTIFICATIONS.md`

### **Por Servicio**
- **Auth:** Endpoints `/auth/*`
- **Email/SMTP:** Ver `email_outlook/`
- **Marketplace:** `api/API_MARKETPLACE_*.md`
- **Peleas:** `api/API_PELEAS_*.md`
- **FCM:** Ver código fuente y tests

### **Por Plataforma**
- **Railway:** `deployments/*_RAILWAY.*`
- **SMTP/DNS:** Ver `email_outlook/CONFIGURACION_DNS.md`
- **Cloudinary:** Ver configuración en código
- **Firebase:** Ver notificaciones y tests

---

## 📞 Contacto para Documentación

- **Issues de Documentación:** Crear issue en repositorio
- **Incidentes Críticos:** Contactar al equipo de backend
- **Actualización de APIs:** Equipo de desarrollo
- **Problemas de Deployment:** Equipo DevOps

---

## 📧 Acceso Rápido - Fix Outlook

**Problema:** Correos no llegan a Outlook/Hotmail/Live

**Solución rápida:**
1. Ver: `email_outlook/CONFIGURACION_DNS.md` ⭐
2. Ejecutar: `python email_outlook/test_email_outlook.py`
3. Verificar: `.\email_outlook\verificar_dns.ps1` (Windows)

---

*Última actualización: 2025-11-20*  
*Mantenido por: Backend Team GalloApp*

# Diagnóstico backend FastAPI (en claro y ordenado)

# Radiografía rápida

| Capa/base | LOC totales | Notas |
|---|---|---|
| app/api | 10,958 | Routers extremadamente grandes (gallos_con_pedigri 2,436; marketplace 808; auth 689; admin 678; vacunas 603; peleas 610; peleas_evento 596) |
| app/services | 6,990 | Servicios voluminosos: pdf_service_reportlab 611; mercadopago_service 521; validation_service 517; genealogy_service 511; email_service 499; cloudinary_service 477; limite_service 420 |
| app/models | 1,234 | Modelos ORM |
| app/schemas | 2,085 | Pydantic |
| app/core | 247 | Config/seguridad |

# Problemas transversales
- HTTP + SQL + negocio mezclados en routers (SQL raw, dicts manuales).
- Sin capa de repositorios; clientes externos creados en routers.
- Falta `response_model` consistente; validación dispersa.
- Manejo de errores/HTTP inconsistente; prints en producción.
- Poca observabilidad (logs estructurados/métricas) y sin tests de servicios.

# Mapa por módulo (tabla resumida)

| Módulo | Archivos clave | Problemas actuales | Movida recomendada |
|---|---|---|---|
| Auth/Seguridad | auth.py, auth_service.py, core/security.py | SQL y lógica en router; sin rotación/blacklist; rate limit inexistente | Servicio de auth + repo; refresh/blacklist; errores uniformes; rate limit |
| Pedigrí/Genealogía | gallos_con_pedigri.py, genealogy_service, multi_image_service | Router gigante con SQL raw; PDF en router | Repo + servicio genealogía; response_model; PDF fuera del router |
| Peleas/Topes/Vacunas | peleas.py, peleas_evento.py, topes.py, vacunas.py | Reglas y SQL en router | DTOs tipados; servicio con reglas de horarios/cupos/duplicados; repos |
| Marketplace | marketplace.py | Publicación/favoritos/moderación mezclados y SQL raw | Servicio marketplace + repo; paginación estable/filtros; fotos vía storage service |
| Inversiones/Reportes/Admin | inversiones.py, reportes.py, admin.py | Queries complejas en router; poca separación | Servicios de reportes con caching/export; repos y filtros tipados |
| Transmisiones/Coliseos | transmisiones.py, evento_transmision model, imagekit_service | Router orquesta storage/video | Servicio de transmisiones con URLs firmadas y estados |
| Suscripciones/Pagos/MP | suscripciones.py, pagos.py, mercadopago.py, mercadopago_service.py | Estados de pago mezclados; webhooks sin idempotencia/firma | Servicio billing con FSM draft/pending/paid/failed/refunded; firma; idempotencia; reconciliación |
| Notificaciones | notifications.py, fcm_simple.py, fcm_suscripciones_service.py | Llamadas directas FCM desde router | Servicio de notificaciones con colas/reintentos; tokens; plantillas |
| Storage/Fotos | fotos_final.py, multi_image_service.py, storage_manager | Cloudinary en router; sin atomicidad BD+storage | Storage service central; operaciones atómicas y limpieza en fallos |

# Plan de ataque (prioridad y criterio de “hecho”)
1) Desacoplar routers top (gallos_con_pedigri, marketplace, auth): servicio + repositorio + `response_model`; meta: 0 SQL en router y -50% LOC router.
2) Billing/MP: FSM de pagos, idempotencia de webhooks, verificación de firma, reconciliación.
3) Auth: refresh con rotación/blacklist, rate limiting, errores uniformes, auditoría de login.
4) Marketplace: servicio con moderación, paginación estable, filtros; fotos vía storage service.
5) Peleas/Topes/Vacunas: DTOs entrada/salida, reglas en servicio, repo único peleas/topes.
6) Genealogía: servicio para árbol/familias, repo para queries, tests de casos límite, PDF fuera del router.
7) Transmisiones: servicio que gestione estados y URLs firmadas.
8) Notificaciones: capa de envío con reintentos, tokens y plantillas; routers solo orquestan.

# Estructura objetivo
- `routers/`: HTTP puro (valida input, llama servicio, usa `response_model`).
- `services/`: reglas de negocio por dominio (auth_service, gallos_service, marketplace_service, billing_service, peleas_service, notifications_service, transmissions_service).
- `repositories/`: acceso a datos SQLAlchemy por dominio.
- `schemas/`: request/response tipados y consistentes.
- `core/`: config, seguridad, manejo uniforme de errores, dependencies.
- `tests/`: unit tests de servicios y flows críticos (auth, pagos, alta gallo, pelea, publicación, webhook MP).

# Métricas de éxito
- Routers críticos sin SQL ni lógica de negocio; LOC router reducido ~50%.
- 100% endpoints con `response_model`; errores uniformes.
- Billing con webhooks idempotentes y FSM de estados.
- Tests mínimos cubriendo auth, pagos MP, alta gallo, pelea, publicación marketplace.

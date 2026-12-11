# Evidencias — Evaluación N.º 4 (BuildCorp)

**Propósito:** entregar evidencias numeradas, verificables y accesibles **antes**
de la sesión de evaluación. Cada captura debe mostrar configuración o resultado
real; una pantalla que solo muestre el nombre de un servicio AWS no acredita su
funcionamiento.

- Informe técnico asociado: [`INFORME_EV4.md`](INFORME_EV4.md)
- Registro de IA: [`../prompts_ia.md`](../prompts_ia.md)
- Accesibilidad (extra): [`ACCESIBILIDAD_WCAG.md`](ACCESIBILIDAD_WCAG.md)

---

## 1. Cómo usar este documento

1. Crear la carpeta `docs/evidencias/` con una subcarpeta por bloque (`P1`…`P8`).
2. Capturar cada evidencia con el nombre indicado, por ejemplo
   `docs/evidencias/P1/P1_01_swagger_endpoints.png`.
3. Marcar la casilla `[x]` cuando la evidencia exista y sea legible.
4. Guardar también la salida de comandos en `.txt` cuando aporte precisión
   (códigos HTTP, resultados de AWS CLI, tests).
5. Antes de entregar, ejecutar la [verificación final](#9-verificación-final).

> **Regla de oro:** toda afirmación del informe debe tener una evidencia que la
> respalde; toda evidencia debe indicar qué demuestra.

---

## 2. Estructura de carpetas sugerida

```text
docs/
├── INFORME_EV4.md
├── EVIDENCIAS_EV4.md
├── ACCESIBILIDAD_WCAG.md
└── evidencias/
    ├── P1/   # DRF, CRUD, serializers, JSON, validaciones
    ├── P2/   # Integración frontend-backend y persistencia
    ├── P3/   # Arquitectura EC2 / RDS / S3
    ├── P4/   # JWT, autorización y credenciales
    ├── P5/   # SonarQube (SAST) y OWASP ZAP (DAST)
    ├── P6/   # API Gateway y throttling
    ├── P7/   # Seguridad RDS y S3
    ├── P8/   # CloudWatch, alarmas y respaldos
    └── transversales/  # README, IA, código, accesibilidad
```

## 3. Convención de nombres

```text
P<bloque>_<número>_<descripción-corta>.<ext>
```

Ejemplos:

- `P1_03_post_categoria_201.png`
- `P6_05_rafaga_429.txt`
- `P7_01_rds_cifrado.png`

Usar minúsculas, sin espacios ni tildes. Si una captura contiene datos
sensibles (correo, IP privada, ARN), se puede tapar el dato, pero **no** la
configuración que se evalúa.

---

## 4. Índice maestro de evidencias

### 4.1 Evaluación práctica (80 puntos)

| ID | Evidencia | Qué demuestra | Archivo esperado | Estado |
|---|---|---|---|---|
| **P1-01** | Swagger UI con los endpoints | API documentada y navegable | `P1/P1_01_swagger.png` | [ ] |
| **P1-02** | `GET /api/v1/categorias/` con JSON | Listado JSON real | `P1/P1_02_get_listado.png` | [ ] |
| **P1-03** | `POST` categoría → `201 Created` | Creación con serializer | `P1/P1_03_post_201.png` | [ ] |
| **P1-04** | `PATCH` categoría → `200 OK` | Actualización parcial | `P1/P1_04_patch_200.png` | [ ] |
| **P1-05** | `DELETE` categoría → `204 No Content` | Eliminación | `P1/P1_05_delete_204.png` | [ ] |
| **P1-06** | Error de validación → `400` | Validaciones y mensajes | `P1/P1_06_validacion_400.png` | [ ] |
| **P1-07** | Categoría con herramientas → `409` | Protección `PROTECT` | `P1/P1_07_protegida_409.png` | [ ] |
| **P1-08** | Salida de la suite completa (20 OK) | Pruebas automatizadas | `P1/P1_08_tests.txt` | [x] |
| **P1-09** | `manage.py check` sin issues | Configuración válida | `P1/P1_09_check.txt` | [x] |
| **P2-01** | Consola antes de autenticarse | Página frontend integrada | `P2/P2_01_consola_inicial.png` | [ ] |
| **P2-02** | Token JWT obtenido (usuario/rol/exp) | Autenticación desde el frontend | `P2/P2_02_token_ok.png` | [ ] |
| **P2-03** | Categoría creada desde la consola | Operación JSON real | `P2/P2_03_crear_categoria.png` | [ ] |
| **P2-04** | Fila visible y contador actualizado | Persistencia reflejada en la UI | `P2/P2_04_tabla_actualizada.png` | [ ] |
| **P2-05** | Verificación en admin o `psql` | El dato está en PostgreSQL | `P2/P2_05_persistencia.png` | [ ] |
| **P2-06** | DevTools → Network con `Authorization: Bearer` | Flujo HTTP/JSON/JWT | `P2/P2_06_devtools_network.png` | [ ] |
| **P3-01** | Diagrama de arquitectura | Separación de capas | `P3/P3_01_arquitectura.png` | [ ] |
| **P3-02** | EC2 frontend/backend en ejecución | Procesamiento separado | `P3/P3_02_ec2.png` | [ ] |
| **P3-03** | RDS `Available` y endpoint | Persistencia separada | `P3/P3_03_rds.png` | [ ] |
| **P3-04** | Bucket S3 con objetos | Almacenamiento separado | `P3/P3_04_s3.png` | [ ] |
| **P3-05** | Django consultando RDS | Conectividad backend → RDS | `P3/P3_05_django_rds.png` | [ ] |
| **P3-06** | Objeto servido por S3/CloudFront | Estáticos funcionando | `P3/P3_06_s3_objeto.png` | [ ] |
| **P4-01** | Respuesta de `/auth/token/` | Access + refresh + rol | `P4/P4_01_token.png` | [ ] |
| **P4-02** | Petición sin token → `401` | Endpoint protegido | `P4/P4_02_401.png` | [ ] |
| **P4-03** | Contratista en endpoint admin → `403` | Autorización RBAC | `P4/P4_03_403.png` | [ ] |
| **P4-04** | Payload del JWT decodificado | `exp`, `role`, `username` | `P4/P4_04_jwt_payload.png` | [ ] |
| **P4-05** | Hash de contraseña en la BD | No hay texto plano | `P4/P4_05_hash.txt` | [x] |
| **P4-06** | `.env` ausente en `git status` | Secretos fuera del repo | `P4/P4_06_git_status.png` | [ ] |
| **P4-07** | `check --deploy` o flags de producción | Configuración segura | `P4/P4_07_deploy.txt` | [ ] |
| **P5-01** | Tablero de SonarQube | Análisis estático ejecutado | `P5/P5_01_sonar_dashboard.png` | [ ] |
| **P5-02** | Hallazgo real + estado | Corrección o justificación | `P5/P5_02_sonar_hallazgo.png` | [ ] |
| **P5-03** | Reporte baseline de ZAP | Análisis dinámico ejecutado | `P5/P5_03_zap_reporte.png` | [ ] |
| **P5-04** | Detalle de una alerta ZAP | Análisis del hallazgo | `P5/P5_04_zap_alerta.png` | [ ] |
| **P5-05** | Comparación SAST/DAST | Informe §5.3 | `P5/P5_05_comparacion.md` | [ ] |
| **P6-01** | API Gateway con ruta y etapa | API expuesta | `P6/P6_01_api_gateway.png` | [ ] |
| **P6-02** | Integración hacia el backend | Gateway → Django | `P6/P6_02_integracion.png` | [ ] |
| **P6-03** | Throttling 2 req/s, burst 5 | Límite configurado | `P6/P6_03_throttle.png` | [ ] |
| **P6-04** | Petición exitosa vía gateway | Endpoint funcional | `P6/P6_04_gateway_200.png` | [ ] |
| **P6-05** | Ráfaga con respuestas `429` | Control comprobado | `P6/P6_05_rafaga_429.txt` | [ ] |
| **P6-06** | Métricas de API Gateway (opcional) | Respaldo en CloudWatch | `P6/P6_06_metricas.png` | [ ] |
| **P7-01** | RDS `StorageEncrypted=true` | Cifrado en reposo | `P7/P7_01_rds_cifrado.png` | [ ] |
| **P7-02** | Security Group 5432 solo desde backend | Acceso restringido | `P7/P7_02_sg_rds.png` | [ ] |
| **P7-03** | RDS no públicamente accesible | Aislamiento | `P7/P7_03_rds_privado.png` | [ ] |
| **P7-04** | Conexión TLS (`sslmode=require`) | Tráfico cifrado | `P7/P7_04_tls.png` | [ ] |
| **P7-05** | S3 Block Public Access activo | Bucket privado | `P7/P7_05_s3_bpa.png` | [ ] |
| **P7-06** | S3 cifrado SSE-S3/KMS | Cifrado en reposo | `P7/P7_06_s3_sse.png` | [ ] |
| **P7-07** | Política IAM/bucket mínima | Control de acceso | `P7/P7_07_s3_politica.png` | [ ] |
| **P7-08** | Acceso por CloudFront o URL prefirmada | Distribución controlada | `P7/P7_08_s3_acceso.png` | [ ] |
| **P7-09** | Versionado habilitado (opcional) | Recuperación de objetos | `P7/P7_09_s3_versionado.png` | [ ] |
| **P8-01** | Métricas de EC2 en CloudWatch | Observabilidad | `P8/P8_01_metricas_ec2.png` | [ ] |
| **P8-02** | Alarma configurada (umbral/periodos) | Alarma operativa | `P8/P8_02_alarma.png` | [ ] |
| **P8-03** | Suscripción SNS confirmada | Notificación | `P8/P8_03_sns.png` | [ ] |
| **P8-04** | RDS con retención de 7 días | Backups automáticos | `P8/P8_04_rds_backup.png` | [ ] |
| **P8-05** | Snapshot manual disponible | Punto de restauración | `P8/P8_05_snapshot.png` | [ ] |
| **P8-06** | Plan/prueba de restauración | Recuperación | `P8/P8_06_restauracion.png` | [ ] |
| **P8-07** | EventBridge + Lambda (ampliación opcional) | Respaldo cada 7 horas | `P8/P8_07_eventbridge.png` | [ ] |

### 4.2 Entregables transversales

| ID | Entregable | Evidencia | Estado |
|---|---|---|---|
| **T-01** | Código fuente | Repositorio con backend, frontend y README | [ ] |
| **T-02** | Informe técnico | `docs/INFORME_EV4.md` con capturas referenciadas | [ ] |
| **T-03** | Evidencias AWS | Bloques P3, P6, P7 y P8 completos | [ ] |
| **T-04** | Informe SAST/DAST | Bloque P5 + §5 del informe | [ ] |
| **T-05** | Evidencias de API | Bloque P1 + P2 + P4 | [ ] |
| **T-06** | Evidencias de respaldo | P8-04, P8-05 y P8-06 | [ ] |
| **T-07** | Uso de IA | `prompts_ia.md` Parte 3 (mínimo 2 recomendaciones) | [ ] |
| **T-08** | Accesibilidad (extra) | `docs/ACCESIBILIDAD_WCAG.md` + Lighthouse | [ ] |

---

## 5. Checklist detallado por bloque

### P1 — DRF, CRUD, serializers, JSON y validaciones (10 pts)

- [ ] **P1-01** `/api/docs/` muestra al menos: categorías, herramientas, contratistas, alquileres y mantenimientos.
- [ ] **P1-02** `GET` devuelve JSON con `count`/`results` y campos del serializer.
- [ ] **P1-03** `POST` devuelve `201` y el objeto con `id`.
- [ ] **P1-04** `PATCH` devuelve `200` y solo cambia el campo enviado.
- [ ] **P1-05** `DELETE` devuelve `204` y el recurso deja de existir.
- [ ] **P1-06** Un dato inválido (por ejemplo, fecha pasada o cantidad 0) devuelve `400` con mensaje claro.
- [ ] **P1-07** Eliminar una categoría con herramientas devuelve `409`, no un error 500.
- [x] **P1-08** La suite completa termina en `OK` (20 pruebas: 11 EV4 + 9 accesibilidad).
- [x] **P1-09** `manage.py check` no reporta issues.

**Comandos de apoyo:**

```bash
# Listar
curl -i http://127.0.0.1:8000/api/v1/categorias/

# Crear (reemplazar TOKEN)
curl -i -X POST http://127.0.0.1:8000/api/v1/categorias/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{"nombre":"Andamios","descripcion":"Estructuras temporales"}'

# Validación: fecha pasada en un alquiler
curl -i -X POST http://127.0.0.1:8000/api/v1/alquileres/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{"contratista":1,"herramienta":1,"fecha_devolucion_estimada":"2020-01-01T00:00:00Z","responsable_obra":"Prueba","firma_digital":"x"}'
```

### P2 — Integración frontend-backend y persistencia PostgreSQL (10 pts)

- [ ] **P2-01** Abrir `/admin/api-consola/` sin token: se ve el formulario y las secciones ocultas.
- [ ] **P2-02** Ingresar credenciales: se muestra “Sesión JWT activa”, usuario, rol y expiración.
- [ ] **P2-03** Crear una categoría desde la consola y leer el mensaje con el código HTTP.
- [ ] **P2-04** La tabla se recarga y muestra la categoría creada con su `id`.
- [ ] **P2-05** Verificar en `/admin/api/categoriaherramienta/` o con `psql` que la fila existe.
- [ ] **P2-06** En DevTools → Network, la solicitud lleva `Authorization: Bearer` y el cuerpo JSON.

**Verificación en PostgreSQL:**

```bash
psql "host=<RDS_ENDPOINT> dbname=bd_buildcorp user=buildcorp_app sslmode=require" \
  -c "SELECT id, nombre, descripcion FROM api_categoriaherramienta ORDER BY id DESC LIMIT 5;"
```

### P3 — Arquitectura EC2, RDS y S3 (10 pts)

- [ ] **P3-01** Diagrama con las capas y flechas de comunicación.
- [ ] **P3-02** Consola EC2 con las instancias `frontend` y `backend` en estado `running`.
- [ ] **P3-03** RDS en estado `Available`, con endpoint y motor PostgreSQL visibles.
- [ ] **P3-04** Bucket S3 con carpetas/objetos de estáticos o media.
- [ ] **P3-05** Desde la EC2 backend, `python manage.py shell` consulta un modelo y responde (conectado a RDS).
- [ ] **P3-06** Un CSS/JS/imagen se sirve desde CloudFront o desde la URL del objeto.

```bash
# Verificar conexión y motor
python manage.py shell -c "from django.db import connection; print(connection.vendor); print(connection.settings_dict['HOST'])"
```

### P4 — JWT, autorización y protección de credenciales (10 pts)

- [ ] **P4-01** `POST /api/v1/auth/token/` devuelve `access`, `refresh` y `user.role`.
- [ ] **P4-02** Sin `Authorization`, un endpoint de escritura devuelve `401`.
- [ ] **P4-03** Un token de contratista contra un endpoint de escritura admin devuelve `403`.
- [ ] **P4-04** Decodificar el payload del access token y mostrar `exp`, `role`, `username`.
- [x] **P4-05** Mostrar `u.password` con prefijo `pbkdf2_sha256$...` y **nunca** la contraseña. (Evidencia de texto generada en `P4/P4_05_hash.txt`.)
- [ ] **P4-06** `git status` no muestra `.env`; `git check-ignore -v .env` confirma la regla.
- [ ] **P4-07** `DJANGO_DEBUG=False` activa redirección HTTPS, cookies seguras y HSTS.

```bash
# Hash de una contraseña y algoritmo
python manage.py shell -c "from django.contrib.auth.hashers import make_password, identify_hasher; h=make_password('ClaveDemo123'); print(h); print(identify_hasher(h).algorithm)"

# Verificar que .env está ignorado
git check-ignore -v .env
```

### P5 — SonarQube (SAST) y OWASP ZAP (DAST) (10 pts)

- [ ] **P5-01** Tablero de SonarQube con el proyecto `buildcorp-ev4` y métricas.
- [ ] **P5-02** Un hallazgo real (por ejemplo, secretos hardcodeados) con su estado `Fixed`/`Closed` o justificación.
- [ ] **P5-03** Reporte de ZAP con el resumen de alertas (High/Medium/Low/Informational).
- [ ] **P5-04** Detalle de al menos una alerta ZAP y su análisis/tratamiento.
- [ ] **P5-05** Comparación SAST vs DAST (está en §5.3 del informe).

```bash
# SAST
sonar-scanner -Dsonar.host.url=http://localhost:9000 -Dsonar.token=$SONAR_TOKEN

# DAST baseline (solo URL autorizada)
docker run --rm -t ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t https://TU_DOMINIO_AUTORIZADO/ -r zap-report.html
```

### P6 — API Gateway con rate limit configurado y comprobado (10 pts)

- [ ] **P6-01** API HTTP con ruta `ANY /{proxy+}` y etapa `prod`.
- [ ] **P6-02** Integración `HTTP_PROXY` hacia la EC2 del backend.
- [ ] **P6-03** Etapa con `ThrottlingRateLimit=2` y `ThrottlingBurstLimit=5`.
- [ ] **P6-04** `GET` a través del gateway devuelve `200` con JSON de la API.
- [ ] **P6-05** Ráfaga de 10 solicitudes muestra `429` al superar el límite.
- [ ] **P6-06** (Opcional) métricas `Count` y `4XX` de API Gateway en CloudWatch.

```bash
# Ejecutar 10 solicitudes y guardar el resultado
for i in $(seq 1 10); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    https://<API_ID>.execute-api.<REGION>.amazonaws.com/prod/api/v1/categorias/
done | tee P6_05_rafaga_429.txt
```

> El throttling es un objetivo: se espera una mezcla de `200` y `429`, no un
> rechazo exacto en una solicitud concreta. La evidencia válida muestra el patrón.

### P7 — Cifrado, permisos y controles en RDS y S3 (10 pts)

- [ ] **P7-01** RDS con `StorageEncrypted: true`.
- [ ] **P7-02** `sg-rds` acepta 5432 **solo** desde `sg-backend`.
- [ ] **P7-03** RDS con `PubliclyAccessible: false`.
- [ ] **P7-04** Conexión con `sslmode=require` y salida `SSL connection`.
- [ ] **P7-05** S3 con las cuatro opciones de Block Public Access activas.
- [ ] **P7-06** S3 con cifrado por defecto SSE-S3 o SSE-KMS.
- [ ] **P7-07** Política IAM/bucket de mínimo privilegio (sin `*` sobre todo el bucket).
- [ ] **P7-08** Objeto accesible por CloudFront/OAC o URL prefirmada, no por bucket público.
- [ ] **P7-09** (Opcional) versionado habilitado.

```bash
aws rds describe-db-instances --db-instance-identifier buildcorp-db \
  --query "DBInstances[0].{Encrypted:StorageEncrypted,Public:PubliclyAccessible,Retention:BackupRetentionPeriod}"

aws s3api get-public-access-block --bucket buildcorp-ev4-static
aws s3api get-bucket-encryption --bucket buildcorp-ev4-static
aws s3api get-bucket-versioning --bucket buildcorp-ev4-static
```

### P8 — CloudWatch, alarmas y respaldos de RDS (10 pts)

- [ ] **P8-01** Gráfico de `CPUUtilization` de la EC2 en CloudWatch.
- [ ] **P8-02** Alarma con umbral, periodos y acción SNS visibles.
- [ ] **P8-03** Suscripción SNS confirmada (correo o endpoint).
- [ ] **P8-04** RDS con `BackupRetentionPeriod=7`.
- [ ] **P8-05** Snapshot manual en estado `available`.
- [ ] **P8-06** Plan o prueba de restauración documentada.
- [ ] **P8-07** (Ampliación) EventBridge Scheduler + Lambda cada 7 horas.

```bash
aws cloudwatch describe-alarms --alarm-names buildcorp-cpu-alta
aws rds describe-db-instances --db-instance-identifier buildcorp-db \
  --query "DBInstances[0].BackupRetentionPeriod"
aws rds describe-db-snapshots --db-instance-identifier buildcorp-db \
  --query "DBSnapshots[].{Id:DBSnapshotIdentifier,Estado:Status}"
```

---

## 6. Evidencias transversales

### 6.1 Código fuente

- [ ] Repositorio accesible con `README.md`, `requirements.txt`, `.env.example` y `docs/`.
- [ ] `git log --oneline` muestra commits de EV4.
- [ ] El `.env` no está versionado.

### 6.2 Uso de IA

- [ ] `prompts_ia.md` Parte 3 con al menos **dos** recomendaciones.
- [ ] Cada recomendación incluye validación con documentación oficial.
- [ ] Cada recomendación indica si se aplicó o se descartó y por qué.
- [ ] La consola JWT y la configuración por entorno son evidencia de aplicación.

### 6.3 Accesibilidad (extra, no puntúa en EV4)

- [ ] `docs/ACCESIBILIDAD_WCAG.md` actualizado.
- [ ] Lighthouse del admin con puntaje 1.0 en las combinaciones documentadas.
- [ ] Pruebas `api/tests_admin_accesibilidad.py` en `OK`.

---

## 7. Comandos de captura (PowerShell y bash)

Guardar salidas de texto en la carpeta correspondiente:

```powershell
# Windows PowerShell
$out = "docs\evidencias\P1\P1_08_tests.txt"
$env:DB_ENGINE = "django.db.backends.sqlite3"
.\.venv\Scripts\python.exe manage.py test api.tests_ev4 -v 2 *>&1 | Tee-Object -FilePath $out

$env:DB_ENGINE = "django.db.backends.sqlite3"
.\.venv\Scripts\python.exe manage.py check *>&1 | Tee-Object -FilePath "docs\evidencias\P1\P1_09_check.txt"
```

```bash
# Linux / macOS
export DB_ENGINE=django.db.backends.sqlite3
python manage.py test api.tests_ev4 -v 2 | tee docs/evidencias/P1/P1_08_tests.txt
python manage.py check | tee docs/evidencias/P1/P1_09_check.txt
```

Para capturas de pantalla:

- **Windows:** `Win + Shift + S` (Recorte y anotación).
- **Navegador:** DevTools (`F12`) → menú → *Capture full size screenshot*.
- Guardar en PNG, legible, sin datos personales innecesarios.

---

## 8. Evidencias mínimas para aprobar cada criterio

| Criterio | Evidencia mínima indispensable |
|---|---|
| P1 | P1-01, P1-03, P1-06, P1-08 |
| P2 | P2-02, P2-03, P2-04, P2-05 |
| P3 | P3-02, P3-03, P3-04, P3-05 |
| P4 | P4-01, P4-02, P4-03, P4-05 |
| P5 | P5-01, P5-03, P5-04 y la comparación |
| P6 | P6-03, P6-04, P6-05 |
| P7 | P7-01, P7-02, P7-05, P7-06 |
| P8 | P8-01, P8-02, P8-04, P8-05 |

Si falta una evidencia mínima, el criterio puede quedar en nivel 1 o 2 aunque la
implementación exista.

---

## 9. Verificación final

Antes de entregar:

- [ ] `docs/evidencias/P1` … `P8` existen y no están vacías.
- [ ] Cada archivo sigue la convención `P<bloque>_<n>_<descripción>`.
- [ ] Las capturas muestran configuración o resultados, no solo nombres de servicios.
- [ ] El informe [`INFORME_EV4.md`](INFORME_EV4.md) referencia este documento.
- [ ] `README.md` describe la puesta en marcha y los endpoints.
- [ ] `manage.py check` sin issues y pruebas en `OK`.
- [ ] `.env` no está versionado y `.env.example` sí.
- [ ] `prompts_ia.md` tiene al menos dos recomendaciones validadas.
- [ ] La URL de producción responde o se documenta la restricción/redeploy.
- [ ] Se probó la ráfaga contra API Gateway y se observó `429`.
- [ ] Se verificó la conexión TLS a RDS.
- [ ] Se confirmó la alarma de CloudWatch y el snapshot de RDS.

---

## 10. Guion rápido para la defensa (5 minutos)

| Tiempo | Qué mostrar | Evidencias |
|---|---|---|
| 1:00 | Crear una categoría en `/admin/api-consola/`, mostrar el `201`, la tabla y la fila en PostgreSQL. | P2-02 → P2-05 |
| 1:30 | Mostrar índice de evidencias: API Gateway, RDS, S3, SG y cifrado. | P3, P6, P7 |
| 0:30 | Mostrar SonarQube, ZAP, alarma CloudWatch y snapshot RDS. | P5, P8 |
| 2:00 | Responder las dos preguntas orales. | §5, §6, §7, §8–§11 del informe |

### Respuestas breves de apoyo

- **¿Hash vs cifrado?** El hash es unidireccional y no usa clave; el cifrado es
  reversible con la clave correcta. Las contraseñas se almacenan con hash + salt +
  KDF lento, nunca cifradas de forma reversible.
- **¿Por qué no MD5?** Está roto para colisiones y es demasiado rápido; permite
  fuerza bruta y rainbow tables con facilidad.
- **¿Qué aporta el salt?** Unicidad por usuario; evita hashes iguales y tablas
  precomputadas.
- **¿Qué es PBKDF2?** Un KDF que aplica muchas iteraciones de un HMAC para
  encarecer la fuerza bruta; Django lo usa con SHA-256 y salt aleatorio.
- **¿API Gateway vs WAF?** Gateway expone y limita la API; WAF filtra tráfico
  malicioso; Shield protege contra DDoS volumétrico. Son capas distintas.
- **¿Por qué HTTP API?** Menor costo y latencia, con el throttling que exige la
  evaluación; REST API se reserva para API keys/usage plans.
- **¿RDS cifrado?** Se define al crear la instancia (`StorageEncrypted`); una
  instancia sin cifrado requiere snapshot cifrado y restauración.
- **¿Snapshot vs backup automático?** El automático es diario + PITR con retención;
  el snapshot es un punto manual que persiste hasta eliminarlo.
- **¿Cómo respaldar cada 7 horas?** EventBridge Scheduler + Lambda que llama a
  `CreateDBSnapshot`; RDS no tiene esa periodicidad nativa.
- **¿Métricas, logs y alarmas?** Métricas son series numéricas; logs son eventos
  textuales; las alarmas evalúan métricas y notifican por SNS.

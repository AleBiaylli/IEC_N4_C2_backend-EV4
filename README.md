# BuildCorp · Evaluación N.º 4 — Programación Backend

Sistema de gestión de flota, arriendos y mantenimiento de equipos de obra,
desarrollado con **Django REST Framework** y **PostgreSQL**, alineado con la
arquitectura AWS exigida en EV4: **EC2 (frontend/backend), RDS, S3, API Gateway,
CloudWatch, SonarQube y OWASP ZAP**.

> Proyecto reutilizado desde la Evaluación 3 y adaptado a los requisitos de EV4.
> El diseño del portal y del panel administrativo accesible (WCAG 2.2 AA) se
> mantiene sin cambios.

---

## 1. Arquitectura objetivo

```mermaid
flowchart LR
    U[Usuario / navegador] -->|HTTPS| CF[CloudFront + OAC]
    U -->|HTTPS| AG[API Gateway HTTP API\nThrottle 2 req/s · burst 5]
    CF --> S3[(Amazon S3\nSSE · Block Public Access)]
    AG --> EC2B[EC2 Backend\nDjango + DRF + Gunicorn]
    EC2F[EC2 Frontend\nNginx / estáticos] --> EC2B
    EC2B -->|TLS 5432| RDS[(Amazon RDS PostgreSQL\nCifrado en reposo)]
    EC2B -->|IAM Role| S3
    EC2B -->|logs/métricas| CW[CloudWatch\nAlarma CPU + SNS]
    SQ[SonarQube\nSAST] -.-> EC2B
    ZAP[OWASP ZAP\nDAST] -.-> AG
```

| Componente | Implementación en el proyecto |
|---|---|
| EC2 frontend | Portal web y panel administrativo accesible. |
| EC2 backend | Django + DRF + Gunicorn detrás de Nginx. |
| RDS PostgreSQL | Persistencia de las 6 entidades del dominio. |
| S3 | Estáticos/media con `django-storages` y CloudFront + OAC. |
| API Gateway | HTTP API con throttling 2 req/s y burst 5. |
| CloudWatch | Métricas de EC2, logs del backend y alarma con SNS. |
| SonarQube (SAST) | Análisis estático del código Python/Django. |
| OWASP ZAP (DAST) | Escaneo pasivo/baseline sobre la URL autorizada. |
| JWT | Access/refresh tokens con SimpleJWT y RBAC. |

La configuración detallada, los comandos de AWS CLI y las capturas que se deben
adjuntar están en [`docs/INFORME_EV4.md`](docs/INFORME_EV4.md) y el checklist de
evidencias en [`docs/EVIDENCIAS_EV4.md`](docs/EVIDENCIAS_EV4.md).

---

## 2. Tecnologías

- **Backend:** Django 6.1, Django REST Framework 3.18, SimpleJWT 5.5.
- **Base de datos:** PostgreSQL (Amazon RDS en producción; SQLite solo para pruebas).
- **Documentación API:** drf-spectacular (Swagger UI y ReDoc).
- **Frontend:** plantillas Django + Bootstrap 5 + panel administrativo accesible.
- **Estáticos:** WhiteNoise en EC2; `django-storages` + S3 + CloudFront en AWS.
- **Servidor de aplicación:** Gunicorn + Nginx.
- **Configuración:** variables de entorno (`python-dotenv` en desarrollo).
- **Calidad/seguridad:** SonarQube, OWASP ZAP, pruebas automatizadas de Django.

---

## 3. Estructura del repositorio

```text
IEC_N4_C2_backend_EV4/
├── IEC_N4_C2_backend/          # settings, urls, wsgi
├── api/                        # modelos, serializers, viewsets, vistas web y pruebas
│   ├── tests_ev4.py            # pruebas JWT + CRUD + carro + checkout
│   └── tests_admin_accesibilidad.py
├── templates/admin/            # panel accesible + consola API JWT
├── static/admin/               # CSS/JS propios del panel y de la consola
├── docs/
│   ├── INFORME_EV4.md          # informe técnico y configuración AWS
│   ├── EVIDENCIAS_EV4.md       # índice numerado de evidencias
│   └── ACCESIBILIDAD_WCAG.md   # declaración técnica WCAG 2.2 AA
├── .env.example                # plantilla de variables (sin secretos)
├── sonar-project.properties    # configuración de SonarQube (SAST)
├── requirements.txt            # dependencias de ejecución
└── requirements-dev.txt        # pruebas y utilidades
```

---

## 4. Puesta en marcha local

### 4.1 Requisitos

- Python 3.12+
- PostgreSQL 15+ (o `DB_ENGINE=django.db.backends.sqlite3` para pruebas)

### 4.2 Entorno virtual y dependencias

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

### 4.3 Variables de entorno

Copia la plantilla y ajusta los valores:

```bash
copy .env.example .env      # Windows
cp .env.example .env        # Linux/macOS
```

`.env` está en `.gitignore`: **nunca** se versiona. Las variables principales son:

| Variable | Uso |
|---|---|
| `DJANGO_SECRET_KEY` | Clave secreta de Django (obligatoria con `DEBUG=False`). |
| `DJANGO_DEBUG` | `True` solo en desarrollo. |
| `DJANGO_ALLOWED_HOSTS` | Dominios/IP permitidos, separados por coma. |
| `DB_ENGINE` | `django.db.backends.postgresql` o `...sqlite3` para pruebas. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Conexión a PostgreSQL/RDS. |
| `DB_SSLMODE` | `require` en RDS para forzar TLS. |
| `USE_S3` | Activa el almacenamiento en S3. |
| `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME` | Bucket y región. |
| `AWS_S3_CUSTOM_DOMAIN` | Dominio de CloudFront con OAC. |
| `JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS` | Duración de los tokens. |
| `DRF_THROTTLE_ANON`, `DRF_THROTTLE_USER` | Límites de defensa en profundidad. |

### 4.4 Base de datos y datos iniciales

```bash
python manage.py migrate
python manage.py loaddata backup_usuarios.json backup_datos.json
python manage.py createsuperuser
python manage.py collectstatic --noinput
python manage.py runserver
```

Portal: `http://127.0.0.1:8000/`
Admin accesible: `http://127.0.0.1:8000/admin/`
Swagger: `http://127.0.0.1:8000/api/docs/`
Consola JWT: `http://127.0.0.1:8000/admin/api-consola/`

---

## 5. API REST y JWT

### 5.1 Endpoints principales

| Método | Endpoint | Descripción | Permiso |
|---|---|---|---|
| POST | `/api/v1/auth/token/` | Obtiene access/refresh + rol. | Público |
| POST | `/api/v1/auth/token/refresh/` | Renueva el access token. | Público (refresh válido) |
| GET/POST | `/api/v1/categorias/` | Lista/crea categorías. | Lectura pública; escritura ADMIN |
| GET/PUT/PATCH/DELETE | `/api/v1/categorias/{id}/` | CRUD de categoría. | Lectura pública; escritura ADMIN |
| GET/POST | `/api/v1/herramientas/` | Lista/crea herramientas. | Lectura pública; escritura ADMIN |
| GET/POST | `/api/v1/contratistas/` | Lista/crea contratistas. | Autenticado; escritura ADMIN |
| GET/POST | `/api/v1/alquileres/` | Lista/crea alquileres. | Autenticado/RBAC |
| GET/POST | `/api/v1/mantenimientos/` | Lista/crea mantenimientos. | Autenticado; escritura ADMIN |
| GET/POST/DELETE | `/api/v1/carro/` | Carro persistente del usuario. | Autenticado |
| POST | `/api/v1/checkout/` | Genera contratos desde el carro. | CONTRATISTA |
| GET | `/api/v1/mis-alquileres/` | Contratos del usuario (o todos si es ADMIN). | Autenticado |
| PATCH | `/api/v1/alquileres/{id}/estado/` | Devuelve/atrasa/reactiva un contrato. | ADMIN; CONTRATISTA solo devolución propia |

También existen acciones personalizadas: `POST /api/v1/herramientas/{id}/enviar_a_mantenimiento/`,
`GET /api/v1/herramientas/disponibles/` y `POST /api/v1/contratistas/{id}/desbloquear/`.

### 5.2 Ejemplo de autenticación y CRUD

```bash
# 1. Obtener tokens
curl -X POST http://127.0.0.1:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"TU_CONTRASEÑA"}'

# 2. Crear una categoría con el access token
curl -X POST http://127.0.0.1:8000/api/v1/categorias/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{"nombre":"Andamios","descripcion":"Estructuras temporales"}'

# 3. Verificar persistencia
curl -H "Authorization: Bearer <ACCESS_TOKEN>" \
  http://127.0.0.1:8000/api/v1/categorias/
```

### 5.3 Integración desde el frontend

La página **`/admin/api-consola/`** (solo staff) demuestra el flujo completo:

1. Envía usuario/contraseña a `/api/v1/auth/token/`.
2. Guarda el access token en `sessionStorage` y lo envía como `Bearer`.
3. Ejecuta CRUD real de categorías con `fetch` + JSON.
4. Renueva el token automáticamente con el refresh token ante un `401`.
5. Inserta los datos con `textContent` para prevenir XSS.

El código está en `static/admin/js/buildcorp-api-console.js` y conserva los
tokens, temas y componentes accesibles de `buildcorp-admin.css`.

---

## 6. Seguridad implementada

- **Contraseñas:** PBKDF2-SHA256 configurado explícitamente en `PASSWORD_HASHERS`;
  nunca se almacenan en texto plano. Los fixtures de evidencia conservan los hashes.
- **Secretos:** `SECRET_KEY`, credenciales de RDS y claves AWS se leen desde el
  entorno; el repositorio solo incluye `.env.example`.
- **Producción:** con `DJANGO_DEBUG=False` se activan `SECURE_SSL_REDIRECT`,
  cookies `Secure`, HSTS, `SECURE_CONTENT_TYPE_NOSNIFF`, `X_FRAME_OPTIONS=DENY`
  y `SECURE_PROXY_SSL_HEADER` si está detrás de un proxy.
- **JWT:** access de 60 minutos, refresh de 1 día, header `Bearer`, RBAC por rol.
- **Autorización:** `IsAdminOrReadOnly` y validación de propiedad del contratista.
- **Rate limiting:** API Gateway (2 req/s, burst 5) + throttles de DRF como
  defensa en profundidad si se accede directo a la EC2.
- **RDS:** Security Group restringido al puerto 5432 desde el backend, cifrado en
  reposo y `sslmode=require` para el tráfico.
- **S3:** Block Public Access, SSE-S3/SSE-KMS, IAM mínimo, CloudFront + OAC y
  URLs prefirmadas para archivos privados.
- **XSS:** la consola API renderiza con `textContent`, no con `innerHTML`.

---

## 7. Pruebas

```bash
# Con SQLite (no requiere PostgreSQL)
DB_ENGINE=django.db.backends.sqlite3 python manage.py test api.tests_ev4 -v 2

# Suite completa (incluye accesibilidad del admin)
DB_ENGINE=django.db.backends.sqlite3 python manage.py test -v 2
```

Cobertura funcional de `api/tests_ev4.py` (11 casos):

- Token JWT con rol y datos del usuario.
- Lectura anónima y escritura protegida.
- CRUD de categorías con JWT.
- Protección de categorías con herramientas asociadas.
- Carro persistente, checkout atómico, control de stock y devolución.
- Restricciones RBAC para contratistas y administradores.
- Acceso a la consola API solo para staff.

---

## 8. Despliegue en AWS (resumen)

1. **RDS PostgreSQL:** subred privada, cifrado en reposo, backups automáticos de
   7 días, Security Group `sg-rds` que solo acepta 5432 desde `sg-backend`.
2. **EC2 backend:** Gunicorn + Nginx, `.env` con `DJANGO_DEBUG=False`,
   `DB_SSLMODE=require`, `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` del dominio.
3. **EC2 frontend:** Nginx sirviendo estáticos o proxy al backend.
4. **S3 + CloudFront:** bucket privado, SSE, Block Public Access, OAC y política
   de bucket que solo permite lectura a CloudFront.
5. **API Gateway HTTP API:** integración al backend, throttling 2 req/s y burst 5;
   prueba de 10 solicitudes para observar `429`.
6. **CloudWatch + SNS:** alarma de `CPUUtilization` y logs del backend.
7. **Respaldos:** backups automáticos de RDS + snapshot manual antes de cambios.

Los comandos completos y las capturas esperadas están en
[`docs/INFORME_EV4.md`](docs/INFORME_EV4.md).

### Gunicorn (ejemplo)

```ini
[Unit]
Description=Gunicorn daemon for BuildCorp EV4
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/var/www/buildcorp
EnvironmentFile=/var/www/buildcorp/.env
ExecStart=/var/www/buildcorp/.venv/bin/gunicorn \
  --access-logfile - --error-logfile - --workers 3 \
  --bind unix:/var/www/buildcorp/buildcorp.sock \
  IEC_N4_C2_backend.wsgi:application

[Install]
WantedBy=multi-user.target
```

### Nginx (ejemplo)

```nginx
server {
    listen 80;
    server_name api.buildcorp.example;

    location /static/ {
        alias /var/www/buildcorp/staticfiles/;
    }

    location / {
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_pass http://unix:/var/www/buildcorp/buildcorp.sock;
    }
}
```

---

## 9. SAST y DAST

```bash
# SonarQube (con servidor local o SonarCloud)
sonar-scanner \
  -Dsonar.projectKey=buildcorp-ev4 \
  -Dsonar.sources=. \
  -Dsonar.exclusions=**/migrations/**,**/staticfiles/**,**/.venv/**

# OWASP ZAP Baseline sobre una URL autorizada
zap-baseline.py -t https://TU_DOMINIO_AUTORIZADO/ -r zap-report.html
```

La configuración estable de SonarQube está en `sonar-project.properties`.
El informe debe comparar qué analiza cada herramienta, qué vulnerabilidades
puede detectar y sus limitaciones. Ver `docs/INFORME_EV4.md` §5.

---

## 10. Documentación y evidencias

- [`docs/INFORME_EV4.md`](docs/INFORME_EV4.md): arquitectura, decisiones,
  configuración AWS paso a paso, seguridad, SAST/DAST, monitoreo y respaldos.
- [`docs/EVIDENCIAS_EV4.md`](docs/EVIDENCIAS_EV4.md): índice numerado de
  evidencias y checklist de capturas.
- [`docs/ACCESIBILIDAD_WCAG.md`](docs/ACCESIBILIDAD_WCAG.md): conformidad
  WCAG 2.2 AA del panel administrativo.
- [`prompts_ia.md`](prompts_ia.md): registro de recomendaciones de IA,
  validación con documentación oficial y decisiones de aplicación/descarte.

---

## 11. Autor

- **Desarrollador:** Alexander Biaylli Lagos Allilef
- **Sección:** IEC_N4_C2
- **Evaluación:** N.º 4 — Programación Backend (Unidad 3: API RESTful, AWS,
  integración y seguridad)
- **Repositorio:** <https://github.com/AleBiaylli/IEC_N4_C2_backend-EV3>
  (reutilizado para EV4 según las reglas de la evaluación)

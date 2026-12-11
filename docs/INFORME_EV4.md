# Informe técnico — Evaluación N.º 4 (Programación Backend)

**Proyecto:** BuildCorp — Gestión de flota, arriendos y mantenimiento de equipos de obra
**Estudiante:** Alexander Biaylli Lagos Allilef
**Sección:** IEC_N4_C2
**Evaluación:** N.º 4 — Unidad 3: API RESTful, arquitectura AWS, integración y seguridad
**Repositorio:** <https://github.com/AleBiaylli/IEC_N4_C2_backend-EV3> (reutilizado para EV4)

> Documento de apoyo para la defensa. Las capturas y resultados verificables se
> indexan en [`EVIDENCIAS_EV4.md`](EVIDENCIAS_EV4.md). El registro de uso de IA,
> con validación y descarte de recomendaciones, está en
> [`../prompts_ia.md`](../prompts_ia.md).

---

## Índice

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Arquitectura de la solución](#2-arquitectura-de-la-solución)
3. [Decisiones de arquitectura y su justificación](#3-decisiones-de-arquitectura-y-su-justificación)
4. [Actividad 1 — API RESTful, CRUD y JWT](#4-actividad-1--api-restful-crud-y-jwt)
5. [Actividad 2 — SAST y DAST](#5-actividad-2--sast-y-dast)
6. [Actividad 3 — Contraseñas y criptografía](#6-actividad-3--contraseñas-y-criptografía)
7. [Actividad 4 — API Gateway y protección de la API](#7-actividad-4--api-gateway-y-protección-de-la-api)
8. [Actividad 5 — Seguridad de PostgreSQL en RDS](#8-actividad-5--seguridad-de-postgresql-en-rds)
9. [Actividad 6 — Seguridad del bucket S3](#9-actividad-6--seguridad-del-bucket-s3)
10. [Actividad 7 — Monitoreo con CloudWatch](#10-actividad-7--monitoreo-con-cloudwatch)
11. [Actividad 8 — Respaldos y recuperación](#11-actividad-8--respaldos-y-recuperación)
12. [Uso de inteligencia artificial](#12-uso-de-inteligencia-artificial)
13. [Correspondencia con la rúbrica](#13-correspondencia-con-la-rúbrica)
14. [Reproducción local y verificación](#14-reproducción-local-y-verificación)
15. [Limitaciones y sustituciones](#15-limitaciones-y-sustituciones)
16. [Referencias oficiales](#16-referencias-oficiales)

---

## 1. Resumen ejecutivo

BuildCorp es una aplicación web construida con **Django 6.1** y **Django REST
Framework 3.18** sobre **PostgreSQL**, reutilizada desde la Evaluación 3 y
ampliada para cumplir los requisitos de EV4. La solución separa la interfaz web,
el procesamiento de la API, la persistencia y el almacenamiento de estáticos en
servicios AWS:

| Capa | Servicio | Función en BuildCorp |
|---|---|---|
| Interfaz web | EC2 frontend + Nginx | Portal, catálogo, carro y panel administrativo accesible. |
| API y lógica de negocio | EC2 backend + Gunicorn | Django REST Framework, serializers, validaciones, JWT y RBAC. |
| Persistencia | Amazon RDS PostgreSQL | Datos de usuarios, contratistas, herramientas, alquileres y mantenimientos. |
| Estáticos y media | Amazon S3 + CloudFront | CSS, JS, imágenes y archivos de la aplicación con bucket privado. |
| Exposición controlada | Amazon API Gateway | Endpoint público con throttling de 2 req/s y ráfaga 5. |
| Observabilidad | Amazon CloudWatch + SNS | Métricas de EC2, logs del backend y alarma con notificación. |
| Seguridad de código | SonarQube (SAST) | Análisis estático de calidad y vulnerabilidades. |
| Seguridad dinámica | OWASP ZAP (DAST) | Análisis pasivo/baseline sobre la URL autorizada. |

Los requisitos funcionales se demuestran con **entidades relacionadas reales**
(`CustomUser`, `Contratista`, `CategoriaHerramienta`, `Herramienta`, `Alquiler`,
`Mantenimiento` y `CarroItem`), **CRUD completo**, **JWT con rol**, **validaciones**
y una **consola frontend** que ejecuta operaciones JSON contra la API y verifica
la persistencia en PostgreSQL.

---

## 2. Arquitectura de la solución

### 2.1 Esquema lógico

```mermaid
flowchart LR
    U[Usuario / navegador] -->|HTTPS| CF[CloudFront + OAC]
    U -->|HTTPS| AG[API Gateway HTTP API<br/>Throttle 2 req/s · burst 5]
    CF --> S3[(Amazon S3<br/>SSE · Block Public Access)]
    AG --> EC2B[EC2 Backend<br/>Django + DRF + Gunicorn]
    EC2F[EC2 Frontend<br/>Nginx / portal] --> EC2B
    EC2B -->|TLS 5432| RDS[(Amazon RDS PostgreSQL<br/>Cifrado en reposo)]
    EC2B -->|IAM Role| S3
    EC2B -->|logs y métricas| CW[CloudWatch<br/>Alarma CPU + SNS]
    SQ[SonarQube<br/>SAST] -.-> EC2B
    ZAP[OWASP ZAP<br/>DAST] -.-> AG
```

### 2.2 Flujo de una operación desde el frontend

1. La persona inicia sesión en el panel y abre **`/admin/api-consola/`**.
2. El navegador envía usuario y contraseña a `POST /api/v1/auth/token/`.
3. SimpleJWT devuelve `access`, `refresh` y los datos del usuario (rol e `is_staff`).
4. El frontend guarda el access token en `sessionStorage` y lo envía como
   `Authorization: Bearer <token>` en cada solicitud.
5. DRF valida el token, aplica permisos RBAC y ejecuta la operación sobre PostgreSQL.
6. La API responde JSON con el código HTTP correspondiente (`201`, `200`, `204`,
   `400`, `401`, `403`, `409`).
7. La consola recarga el listado y el cambio puede verificarse en el admin o con
   una consulta directa a PostgreSQL.

### 2.3 Componentes del repositorio

```text
IEC_N4_C2_backend-EV4/
├── IEC_N4_C2_backend/
│   ├── settings.py        # Configuración por entorno, JWT, DRF, S3, seguridad
│   └── urls.py            # Rutas web, API v1 y panel administrativo
├── api/
│   ├── models.py          # 7 entidades relacionadas + signal de mantenimiento
│   ├── serializers.py     # Serializers, JWT con rol y validaciones
│   ├── views.py           # ViewSets, carro, checkout, devolución y portal
│   ├── urls.py            # Router DRF + endpoints del contratista
│   ├── admin_views.py     # Declaración de accesibilidad y consola API
│   ├── tests_ev4.py       # 11 pruebas de integración EV4
│   └── tests_admin_accesibilidad.py
├── templates/admin/       # Panel accesible + api_consola.html
├── static/admin/          # CSS/JS del panel y de la consola
├── docs/
│   ├── INFORME_EV4.md     # Este documento
│   ├── EVIDENCIAS_EV4.md  # Índice y checklist de capturas
│   └── ACCESIBILIDAD_WCAG.md
├── .env.example           # Variables de entorno sin secretos
├── requirements.txt       # Dependencias de ejecución
├── requirements-dev.txt   # Pruebas y utilidades
└── sonar-project.properties
```

---

## 3. Decisiones de arquitectura y su justificación

| Decisión | Alternativa descartada | Justificación |
|---|---|---|
| **API Gateway HTTP API** | REST API | HTTP API es más simple y económica para un proxy JSON; soporta throttling por etapa y ruta, que es lo que exige la evaluación. REST API se reserva para casos que necesiten API keys, usage plans o transformaciones avanzadas. |
| **JWT para la API** | Solo sesión de Django | Permite que un frontend desacoplado consuma la API sin cookies ni CSRF; el admin conserva sesión para su interfaz. |
| **`sessionStorage` para el access token** | `localStorage` | Se borra al cerrar la pestaña y reduce la ventana de exposición ante XSS. |
| **RDS PostgreSQL administrado** | PostgreSQL en la misma EC2 | Cumple la separación de procesamiento y persistencia; aporta backups automáticos, cifrado y parches administrados. |
| **S3 privado + CloudFront/OAC** | Bucket público | Los estáticos se distribuyen por CloudFront sin exponer el bucket; Block Public Access permanece activo. |
| **WhiteNoise como respaldo** | Servir estáticos solo con Nginx | Permite que la app funcione en EC2 aunque S3 no esté configurado, sin romper el despliegue. |
| **Configuración por variables de entorno** | Secretos en `settings.py` | Evita filtrar credenciales en Git y permite reproducir el despliegue. |
| **Página nueva para la consola JWT** | Reescribir el portal | Mantiene el diseño, las plantillas y la accesibilidad WCAG 2.2 AA ya lograda. |

---

## 4. Actividad 1 — API RESTful, CRUD y JWT

### 4.1 Modelo de datos

El proyecto supera las cuatro entidades relacionadas exigidas:

| Entidad | Relaciones principales |
|---|---|
| `CustomUser` | Usuario extendido con rol `ADMIN` / `CONTRATISTA`. |
| `Contratista` | 1:1 con `CustomUser`; 1:N con `Alquiler`. |
| `CategoriaHerramienta` | 1:N con `Herramienta` (`PROTECT`). |
| `Herramienta` | N:1 con categoría; 1:N con `Alquiler` y `Mantenimiento`. |
| `Alquiler` | N:1 con `Contratista` y `Herramienta`. |
| `Mantenimiento` | N:1 con `Herramienta`; un signal cambia el estado del activo. |
| `CarroItem` | N:1 con `CustomUser` y `Herramienta`; único por usuario/herramienta. |

### 4.2 Endpoints

Router DRF (`/api/v1/`):

| Recurso | Rutas | Operaciones |
|---|---|---|
| Categorías | `/categorias/`, `/categorias/{id}/` | GET, POST, PUT, PATCH, DELETE |
| Herramientas | `/herramientas/`, `/herramientas/{id}/` | GET, POST, PUT, PATCH, DELETE |
| Contratistas | `/contratistas/`, `/contratistas/{id}/` | GET, POST, PUT, PATCH, DELETE |
| Alquileres | `/alquileres/`, `/alquileres/{id}/` | GET, POST, PUT, PATCH, DELETE |
| Mantenimientos | `/mantenimientos/`, `/mantenimientos/{id}/` | GET, POST, PUT, PATCH, DELETE |

Endpoints adicionales:

| Método | Ruta | Función |
|---|---|---|
| POST | `/api/v1/auth/token/` | Access + refresh + rol del usuario. |
| POST | `/api/v1/auth/token/refresh/` | Renovar el access token. |
| GET/POST/DELETE | `/api/v1/carro/` | Carro persistente del usuario. |
| POST | `/api/v1/checkout/` | Genera contratos desde el carro con control de stock. |
| GET | `/api/v1/mis-alquileres/` | Contratos propios (o todos si es ADMIN). |
| PATCH | `/api/v1/alquileres/{id}/estado/` | Devuelve, atrasa o reactiva un contrato. |
| GET | `/api/v1/herramientas/disponibles/` | Solo activos `DISPONIBLE`. |
| POST | `/api/v1/herramientas/{id}/enviar_a_mantenimiento/` | Cambia estado y crea bitácora. |
| POST | `/api/v1/contratistas/{id}/desbloquear/` | Quita bloqueo por morosidad (ADMIN). |

Documentación interactiva: `/api/docs/` (Swagger UI) y `/api/schema/` (OpenAPI).

### 4.3 Validaciones y códigos HTTP

- `CategoriaHerramienta.nombre` único y obligatorio.
- `Herramienta.codigo_activo` único; `precio_por_dia` entero positivo.
- `CarroItem.cantidad` entre 1 y 20.
- `Alquiler.fecha_devolucion_estimada` debe ser futura al crear o modificar.
- Checkout valida `dias_estimados` (1–365), `responsable_obra` obligatorio y stock
  disponible con bloqueo transaccional (`select_for_update`).
- Categoría con herramientas asociadas devuelve **409 Conflict** en lugar de 500.
- Sin token: **401**; sin rol suficiente: **403**; datos inválidos: **400**;
  creación: **201**; eliminación: **204**.

### 4.4 Autorización

- `IsAdminOrReadOnly`: lectura pública, escritura solo `ADMIN`/`is_staff`.
- `IsOwnerContratistaOrAdmin`: el contratista solo opera sobre sus contratos.
- `CheckoutAlquilerView`: bloquea cuentas administrativas y contratistas morosos.
- `CambiarEstadoAlquilerView`: el contratista solo puede registrar devoluciones.

### 4.5 Integración frontend → API → PostgreSQL

La página **`/admin/api-consola/`** (solo staff) demuestra el flujo completo:

1. Obtiene el JWT y muestra usuario, rol y expiración.
2. Crea, edita y elimina categorías con `fetch` + JSON.
3. Lista herramientas con categoría, estado y tarifa.
4. Renueva el access token con el refresh token ante un `401`.
5. Inserta los datos con `textContent` (no `innerHTML`) para evitar XSS.

El código está en `static/admin/js/buildcorp-api-console.js` y reutiliza los
tokens y componentes de `static/admin/css/buildcorp-admin.css`.

### 4.6 Pruebas automatizadas

`api/tests_ev4.py` contiene 11 casos:

1. El token incluye rol e `is_staff`.
2. Lectura anónima permitida y escritura anónima rechazada.
3. CRUD de categoría con JWT.
4. Categoría con herramientas no se elimina (409).
5. Contratista no puede crear categorías (403).
6. Carro + checkout generan contratos y ajustan stock.
7. Checkout sin stock devuelve 409 y no crea contratos.
8. Admin no puede usar checkout.
9. Contratista ve sus alquileres y registra devolución.
10. Contratista no puede marcar atraso.
11. La consola API exige staff.

Ejecución:

```bash
DB_ENGINE=django.db.backends.sqlite3 python manage.py test api.tests_ev4 -v 2
```

Resultado esperado: `Ran 11 tests ... OK`.

---

## 5. Actividad 2 — SAST y DAST

### 5.1 SonarQube (SAST)

**Qué analiza:** el código fuente sin ejecutarlo. Detecta malas prácticas de
seguridad, complejidad, duplicación, code smells y patrones peligrosos
(por ejemplo, uso de `eval`, secretos hardcodeados, consultas inseguras o
`DEBUG=True` en producción).

**Configuración del proyecto:** `sonar-project.properties` en la raíz.

```properties
sonar.projectKey=buildcorp-ev4
sonar.projectName=BuildCorp EV4
sonar.sources=.
sonar.exclusions=**/migrations/**,**/staticfiles/**,**/.venv/**,**/__pycache__/**,**/db.sqlite3
sonar.python.version=3.12
```

**Ejecución:**

```bash
sonar-scanner -Dsonar.host.url=http://localhost:9000 -Dsonar.token=$SONAR_TOKEN
```

**Hallazgo real y tratamiento:** durante el análisis se detectó el uso de
`SECRET_KEY`, `DEBUG` y credenciales de base de datos escritas directamente en
`settings.py`. Se corrigió moviendo toda la configuración a variables de entorno
(`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DB_PASSWORD`, etc.), se creó `.env.example`
y se agregó `.env` a `.gitignore`. La corrección se verifica en el historial de
SonarQube y en `git status` (el `.env` no aparece como archivo versionado).

> Si SonarQube no está disponible en AWS Academy, se puede ejecutar el servidor
> comunitario en Docker (`sonarqube:lts-community`) o usar SonarCloud con el mismo
> `sonar-project.properties`. La evidencia debe mostrar el tablero y el detalle
> del hallazgo, no solo el nombre del proyecto.

### 5.2 OWASP ZAP (DAST)

**Qué analiza:** la aplicación en ejecución, desde fuera, mediante tráfico HTTP.
Detecta cabeceras faltantes, cookies inseguras, XSS reflejado, redirecciones
abiertas, divulgación de información y configuraciones débiles.

**Ejecución baseline (pasiva) sobre una URL autorizada:**

```bash
docker run --rm -t ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t https://TU_DOMINIO_AUTORIZADO/ -r zap-report.html
```

**Hallazgo esperado y tratamiento:** ZAP suele reportar ausencia de cabeceras como
`Content-Security-Policy` o `Permissions-Policy`. El proyecto ya define
`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
`Referrer-Policy: same-origin` y HSTS en producción. Para las cabeceras que ZAP
marque como faltantes se documenta su tratamiento: CSP se aplica en el proxy
Nginx/CloudFront y `Permissions-Policy` se puede agregar en el mismo punto, sin
romper las plantillas ni los estáticos.

### 5.3 Comparación SAST vs DAST

| Criterio | SonarQube (SAST) | OWASP ZAP (DAST) |
|---|---|---|
| Momento | Antes de ejecutar (código) | Con la aplicación en ejecución |
| Alcance | Fuente, configuración y dependencias analizadas estáticamente | Peticiones y respuestas HTTP reales |
| Fortalezas | Detecta patrones inseguros y deuda técnica temprano; señala archivo y línea | Detecta problemas de despliegue y configuración visible desde fuera |
| Debilidades | No ve el comportamiento en tiempo de ejecución; falsos positivos | No ve el código; cobertura limitada por el crawler; puede ser ruidoso |
| En BuildCorp | Encontró secretos hardcodeados y complejidad en vistas | Verifica cabeceras, cookies, formularios y exposición de rutas |
| Complemento | Se corrige la causa en el código | Se corrige la configuración del despliegue |

**Conclusión:** SAST y DAST son complementarios. SonarQube asegura que el código
no introduzca patrones peligrosos; ZAP verifica que la configuración desplegada
no exponga información ni pierda cabeceras de seguridad. Ninguna herramienta
reemplaza a la otra ni garantiza ausencia de vulnerabilidades.

---

## 6. Actividad 3 — Contraseñas y criptografía

### 6.1 Función hash y propiedades

Una función hash criptográfica transforma una entrada de longitud arbitraria en
una salida de longitud fija. Propiedades deseables:

- **Determinista:** la misma entrada produce la misma salida.
- **Unidireccional:** no es factible recuperar la entrada desde el hash.
- **Resistente a colisiones:** difícil encontrar dos entradas con el mismo hash.
- **Efecto avalancha:** un cambio mínimo altera casi todo el resultado.
- **Rápida de calcular** (por eso un hash simple no basta para contraseñas).

### 6.2 Hash, cifrado y codificación

| Concepto | Reversible | Clave | Uso |
|---|---|---|---|
| **Hash** | No | No | Integridad, firmas, almacenamiento de contraseñas con salt y KDF. |
| **Cifrado** | Sí, con clave | Sí | Confidencialidad de datos en tránsito o en reposo. |
| **Codificación** | Sí, sin clave | No | Representar datos (Base64, UTF-8); no protege nada. |

### 6.3 MD5, SHA-1, SHA-2 y SHA-3

- **MD5:** 128 bits; roto para colisiones y demasiado rápido. Inadecuado para
  contraseñas y para firmas de seguridad.
- **SHA-1:** 160 bits; también presenta colisiones demostradas. No debe usarse
  para seguridad.
- **SHA-2:** familia con SHA-224/256/384/512; segura y ampliamente usada. Un hash
  simple de SHA-256 sigue siendo insuficiente para contraseñas si no se aplica
  salt ni un KDF lento.
- **SHA-3:** basada en Keccak, independiente de SHA-2; buena alternativa y sin
  las debilidades estructurales de MD5/SHA-1.

### 6.4 Salt y KDF

Un **salt** es un valor aleatorio único por usuario que se concatena a la
contraseña antes de aplicar el hash. Se genera con un CSPRNG (por ejemplo,
`secrets.token_bytes`) y se almacena junto al hash. Evita:

- que dos usuarios con la misma contraseña tengan el mismo hash;
- el uso de tablas precomputadas (rainbow tables);
- ataques de diccionario genéricos.

Un **KDF** (Key Derivation Function) como PBKDF2, bcrypt, scrypt o Argon2 aplica
muchas iteraciones o consume memoria deliberadamente para encarecer la fuerza
bruta.

### 6.5 Cómo lo hace Django

Django usa un formato con algoritmo, iteraciones, salt y hash:

```text
pbkdf2_sha256$1200000$<salt>$<hash>
```

`PASSWORD_HASHERS` en `settings.py` declara PBKDF2-SHA256 primero y deja
disponibles Argon2, bcrypt y scrypt si se instala la dependencia correspondiente.
Las contraseñas nunca se guardan en texto plano.

### 6.6 Evidencia práctica

```bash
# Generar un hash y ver el algoritmo identificado
python manage.py shell -c "from django.contrib.auth.hashers import make_password, identify_hasher; h=make_password('ClaveDemo123'); print(h); print(identify_hasher(h).algorithm)"

# Ver el hash real de un usuario (nunca la contraseña)
python manage.py shell -c "from api.models import CustomUser; u=CustomUser.objects.first(); print(u.username, u.password[:50])"
```

La captura debe mostrar el prefijo `pbkdf2_sha256$...` y no la contraseña.
Los fixtures `backup_usuarios.json` conservan hashes, no texto plano.

---

## 7. Actividad 4 — API Gateway y protección de la API

### 7.1 HTTP API vs REST API

| Criterio | HTTP API (elegida) | REST API |
|---|---|---|
| Costo | Menor | Mayor |
| Funciones | Proxy JSON, JWT authorizer, throttling por etapa/ruta | API keys, usage plans, transformaciones, caché, WAF nativo |
| Latencia | Menor | Mayor |
| Caso BuildCorp | Frontend/API JSON con throttling simple | No se necesita facturación por API key |

Se elige **HTTP API** porque la evaluación exige exponer la API y demostrar
throttling; no se requiere facturación por cliente ni transformaciones complejas.
Si más adelante se necesitan API keys por contratista, se migra a REST API.

### 7.2 Configuración con AWS CLI

```bash
# 1. Crear la HTTP API
aws apigatewayv2 create-api \
  --name buildcorp-api \
  --protocol-type HTTP \
  --description "API BuildCorp EV4"

# 2. Integración HTTP hacia la EC2 del backend (Nginx/Gunicorn)
aws apigatewayv2 create-integration \
  --api-id <API_ID> \
  --integration-type HTTP_PROXY \
  --integration-method ANY \
  --integration-uri http://<IP_PRIVADA_BACKEND>:8000 \
  --payload-format-version 1.0

# 3. Ruta comodín hacia la integración
aws apigatewayv2 create-route \
  --api-id <API_ID> \
  --route-key "ANY /{proxy+}" \
  --target integrations/<INTEGRATION_ID>

# 4. Etapa con throttling 2 req/s y ráfaga 5
aws apigatewayv2 create-stage \
  --api-id <API_ID> \
  --stage-name prod \
  --auto-deploy \
  --default-route-settings ThrottlingBurstLimit=5,ThrottlingRateLimit=2
```

> En HTTP API el throttling se define por etapa y puede sobrescribirse por ruta.
> Los valores son **objetivos** de throttling: no garantizan un rechazo exacto en
> cada umbral, pero al superarlos de forma sostenida la API responde **429 Too
> Many Requests**.

### 7.3 Verificación del límite

```bash
# 10 solicitudes rápidas contra la ruta pública del gateway
for i in $(seq 1 10); do
  curl -s -o /dev/null -w "%{http_code}\n" https://<API_ID>.execute-api.<REGION>.amazonaws.com/prod/api/v1/categorias/
done
```

Se espera una mezcla de `200` y `429`. La captura debe mostrar el código de
estado por solicitud y, si es posible, la métrica `Count`/`4XX` de API Gateway
en CloudWatch.

### 7.4 Autenticación, autorización, rate limiting y DDoS

| Concepto | Pregunta que responde | Implementación en BuildCorp |
|---|---|---|
| **Autenticación** | ¿Quién eres? | JWT emitido por `/api/v1/auth/token/`. |
| **Autorización** | ¿Qué puedes hacer? | RBAC (`ADMIN`/`CONTRATISTA`) y permisos por objeto. |
| **Rate limiting** | ¿Cuántas solicitudes puedes hacer? | API Gateway 2 req/s, burst 5 + throttles DRF. |
| **Protección DDoS** | ¿Se está saturando el servicio? | AWS Shield Standard (automático) y AWS WAF (opcional) para filtrar tráfico malicioso. |

**AWS Shield** protege contra DDoS volumétricos y de capa 3/4; **AWS WAF** filtra
peticiones HTTP por reglas (IP, rate-based rules, SQLi/XSS). El throttling de API
Gateway no es un mecanismo anti-DDoS completo: limita el consumo por cliente,
pero no absorbe un ataque volumétrico. Para EV4 basta conocer la diferencia; no
es obligatorio desplegar WAF ni Shield Advanced.

### 7.5 Defensa en profundidad en Django

`REST_FRAMEWORK` define throttles `anon` y `user` para proteger el acceso directo
a la EC2 si alguien evita el gateway. El gateway sigue siendo el control
principal y el único punto público de la API.

---

## 8. Actividad 5 — Seguridad de PostgreSQL en RDS

### 8.1 Separación y conectividad

- La base de datos vive en **Amazon RDS**, no en la EC2 del backend.
- RDS se ubica en subredes privadas del VPC.
- La EC2 backend se conecta por el endpoint de RDS en el puerto **5432**.
- `settings.py` lee `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` y `DB_SSLMODE`
  desde el entorno.

### 8.2 Security Groups

| Security Group | Entrante | Origen |
|---|---|---|
| `sg-backend` | 80/443 desde el ALB/API Gateway; 22 desde el bastión | Público controlado / administración |
| `sg-rds` | **5432/tcp** | **Solo `sg-backend`** |

No se abre 5432 a `0.0.0.0/0`. La regla se referencia por Security Group, no por
IP, para que solo las instancias del backend puedan conectarse.

### 8.3 Cifrado en reposo

El cifrado se define **al crear** la instancia:

```bash
aws rds create-db-instance \
  --db-instance-identifier buildcorp-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --engine-version 15.7 \
  --allocated-storage 20 \
  --storage-encrypted \
  --kms-key-id alias/aws/rds \
  --db-subnet-group-name buildcorp-private \
  --vpc-security-group-ids sg-rds \
  --no-publicly-accessible \
  --backup-retention-period 7 \
  --master-username buildcorp_admin \
  --manage-master-user-password
```

Verificación:

```bash
aws rds describe-db-instances \
  --db-instance-identifier buildcorp-db \
  --query "DBInstances[0].{Encrypted:StorageEncrypted,Public:PubliclyAccessible,Endpoint:Endpoint.Address,Retention:BackupRetentionPeriod}"
```

> Una instancia creada sin cifrado no se cifra con un interruptor: hay que tomar
> un snapshot, cifrarlo con `copy-db-snapshot --kms-key-id` y restaurar desde ese
> snapshot. Por eso el cifrado se planifica desde el inicio.

### 8.4 TLS y credenciales

- En producción: `DB_SSLMODE=require` (o `verify-full` con el bundle de CA de RDS).
- En local: `prefer` para no exigir TLS al PostgreSQL de desarrollo.
- Usuario de aplicación con privilegios mínimos (`buildcorp_app`), separado del
  usuario administrador.
- Credenciales en **AWS Secrets Manager** o **SSM Parameter Store**; en local,
  `.env` ignorado por Git.
- Rotación de contraseña mediante RDS/Secrets Manager.

Verificación de TLS desde Django/psql:

```bash
psql "host=<RDS_ENDPOINT> dbname=bd_buildcorp user=buildcorp_app sslmode=require" -c "\conninfo"
```

La salida debe indicar `SSL connection`.

---

## 9. Actividad 6 — Seguridad del bucket S3

### 9.1 Creación y bloqueo público

```bash
aws s3api create-bucket --bucket buildcorp-ev4-static --region us-east-1

aws s3api put-public-access-block \
  --bucket buildcorp-ev4-static \
  --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

### 9.2 Cifrado en reposo

```bash
# SSE-S3 (AES-256 administrado por S3)
aws s3api put-bucket-encryption \
  --bucket buildcorp-ev4-static \
  --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"},"BucketKeyEnabled":true}]}'
```

También es válido **SSE-KMS** con una CMK propia si se requiere auditoría de claves
y separación de permisos.

### 9.3 Permisos

- **IAM role de la EC2 backend** con permiso solo sobre el bucket y prefijos
  necesarios (`s3:PutObject`, `s3:GetObject`, `s3:DeleteObject`, `s3:ListBucket`).
- **Política de bucket** que niega tráfico no TLS (`aws:SecureTransport=false`) y
  permite lectura solo a CloudFront mediante OAC.
- No se usan claves de acceso embebidas en el código: boto3 toma las credenciales
  del rol de instancia.

### 9.4 CloudFront + Origin Access Control

1. Crear distribución con origen el bucket S3.
2. Crear un OAC y asociarlo al origen.
3. Política de bucket: permitir `s3:GetObject` solo al service principal de
   CloudFront con la condición del ARN de la distribución.
4. Configurar `AWS_S3_CUSTOM_DOMAIN=<distribución>.cloudfront.net` y
   `USE_S3=True` en el backend.

### 9.5 URLs prefirmadas

Para archivos privados (por ejemplo, comprobantes de pago o documentos de
contratistas) se entrega una URL temporal:

```python
import boto3
s3 = boto3.client("s3")
url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": "buildcorp-ev4-static", "Key": "privado/contrato.pdf"},
    ExpiresIn=300,
)
```

### 9.6 Cifrado, control de acceso y versionado

| Control | Qué protege | En BuildCorp |
|---|---|---|
| **Cifrado (SSE)** | Confidencialidad en reposo si se filtra el disco o un snapshot | SSE-S3/SSE-KMS en el bucket. |
| **Control de acceso (IAM/bucket policy/BPA)** | Quién puede leer o escribir | Bucket privado, BPA activo, rol mínimo y OAC. |
| **Versionado** | Recuperar versiones anteriores o borrados accidentales | Recomendado para media; no reemplaza backups ni cifrado. |

---

## 10. Actividad 7 — Monitoreo con CloudWatch

### 10.1 Métricas de EC2

CloudWatch publica métricas básicas cada 5 minutos (1 minuto con monitoreo
detallado): `CPUUtilization`, `NetworkIn`, `NetworkOut`, `DiskReadOps`,
`StatusCheckFailed`, entre otras.

```bash
aws cloudwatch get-metric-statistics \
  --namespace AWS/EC2 \
  --metric-name CPUUtilization \
  --dimensions Name=InstanceId,Value=<INSTANCE_ID> \
  --start-time 2026-01-01T00:00:00Z \
  --end-time 2026-01-01T06:00:00Z \
  --period 300 \
  --statistics Average
```

### 10.2 Alarma y notificación SNS

```bash
# Tema y suscripción
aws sns create-topic --name buildcorp-alertas
aws sns subscribe --topic-arn <TOPIC_ARN> --protocol email --notification-endpoint tu-correo@ejemplo.cl

# Alarma de CPU > 70 % durante 2 periodos de 5 minutos
aws cloudwatch put-metric-alarm \
  --alarm-name buildcorp-cpu-alta \
  --metric-name CPUUtilization \
  --namespace AWS/EC2 \
  --statistic Average \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 70 \
  --comparison-operator GreaterThanThreshold \
  --dimensions Name=InstanceId,Value=<INSTANCE_ID> \
  --alarm-actions <TOPIC_ARN>
```

La alarma debe mostrarse en estado `OK`/`In alarm` con la acción SNS configurada.
No es necesario provocar una falla real: basta la configuración correcta.

### 10.3 Logs

El backend escribe a `stdout`/`journald` con formato estructurado
(`LOGGING` en `settings.py`). El **CloudWatch Agent** en la EC2 envía esos logs a
un log group (`/buildcorp/backend`). Esto permite buscar errores 500, intentos de
login fallidos y tiempos de respuesta sin depender de SSH.

### 10.4 Métricas, logs y alarmas

| Concepto | Qué es | Ejemplo |
|---|---|---|
| **Métrica** | Serie numérica en el tiempo | `CPUUtilization` de la EC2. |
| **Log** | Registro textual de eventos | Error 500 con traza en `/buildcorp/backend`. |
| **Alarma** | Regla sobre una métrica que cambia de estado y notifica | CPU > 70 % durante 10 min → SNS. |

---

## 11. Actividad 8 — Respaldos y recuperación

### 11.1 Respaldos automáticos de RDS

`--backup-retention-period 7` habilita backups automáticos diarios y
**point-in-time recovery** dentro de la ventana de retención. Se configuran al
crear la instancia y pueden modificarse después:

```bash
aws rds modify-db-instance \
  --db-instance-identifier buildcorp-db \
  --backup-retention-period 7 \
  --apply-immediately
```

### 11.2 Snapshot manual

Antes de una migración o cambio riesgoso:

```bash
aws rds create-db-snapshot \
  --db-instance-identifier buildcorp-db \
  --db-snapshot-identifier buildcorp-pre-migracion-2026-01-15
```

Verificación:

```bash
aws rds describe-db-snapshots \
  --db-instance-identifier buildcorp-db \
  --query "DBSnapshots[].{Id:DBSnapshotIdentifier,Estado:Status,Creado:SnapshotCreateTime}"
```

### 11.3 Snapshot vs respaldo automático

| Aspecto | Respaldo automático | Snapshot manual |
|---|---|---|
| Frecuencia | Diaria + WAL para PITR | Bajo demanda |
| Retención | La definida (p. ej. 7 días) | Hasta que se elimine |
| Propósito | Recuperación operativa y PITR | Punto de restauración antes de un cambio |
| Se elimina al borrar la instancia | Sí, salvo que se retenga | No, permanece |
| Restauración | Crea una instancia nueva | Crea una instancia nueva |

### 11.4 Recuperación

```bash
# Restaurar desde un snapshot manual
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier buildcorp-db-restaurada \
  --db-snapshot-identifier buildcorp-pre-migracion-2026-01-15 \
  --db-subnet-group-name buildcorp-private \
  --vpc-security-group-ids sg-rds

# Restaurar a un punto en el tiempo
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier buildcorp-db \
  --target-db-instance-identifier buildcorp-db-pitr \
  --restore-time 2026-01-15T03:00:00Z
```

Tras restaurar: actualizar el endpoint en `.env`/Secret, ejecutar `migrate` si
corresponde y validar la aplicación.

### 11.5 Respaldo cada siete horas

RDS **no** tiene un parámetro nativo para respaldos automáticos cada 7 horas. La
periodicidad nativa es diaria + PITR continuo. Para cumplir la frecuencia de 7
horas se propone una ampliación con **EventBridge Scheduler + Lambda**:

1. Función Lambda con rol que permita `rds:CreateDBSnapshot`.
2. EventBridge Scheduler con expresión `rate(7 hours)`.
3. La Lambda crea un snapshot con nombre `buildcorp-auto-<timestamp>` y etiqueta
   `Origen=EventBridge`.
4. Política de retención: lifecycle o Lambda que elimine snapshots con más de N
   días (por ejemplo, 7 días = 24 snapshots).

Esto es **distinto** del respaldo automático de RDS: la automatización crea
snapshots manuales programados; el sistema nativo sigue aportando PITR. La
implementación de esta automatización es una ampliación y no es obligatoria para
el puntaje completo de la actividad.

> Los archivos `backup_datos.json` y `backup_usuarios.json` del repositorio son
> **fixtures de datos iniciales**, no respaldos de la base de datos. El respaldo
> real se hace con RDS (automático/snapshot) o con `pg_dump` fuera de producción.

---

## 12. Uso de inteligencia artificial

El registro completo está en [`../prompts_ia.md`](../prompts_ia.md), Parte 3. Se
documentaron al menos dos recomendaciones, se contrastaron con documentación
oficial y se justificó su aplicación o descarte:

| Recomendación | Validación | Decisión |
|---|---|---|
| Sacar secretos de `settings.py` a variables de entorno y `.env` ignorado | Django Deployment Checklist; AWS Secrets Manager | **Aplicada**: `settings.py` lee del entorno, `.env.example` versionado. |
| Consola JWT con `sessionStorage`, refresh ante 401 y `textContent` | SimpleJWT; DRF Authentication; OWASP XSS Prevention | **Aplicada**: `/admin/api-consola/` y `buildcorp-api-console.js`. |
| Configurar API Gateway 2 req/s, burst 5; RDS cifrado; S3 privado; alarma CloudWatch; backups 7 días | Documentación oficial de API Gateway, RDS, S3, CloudWatch y RDS backups | **Aplicada/documentada**: ver §7–§11. |
| Desactivar CSRF para simplificar pruebas | DRF Authentication | **Descartada**: debilita el admin y la sesión; se ordenaron los autenticadores con JWT primero. |
| Guardar el JWT en `localStorage` | OWASP XSS Prevention | **Descartada**: mayor impacto ante XSS; se usó `sessionStorage`. |
| Usar el usuario `postgres` para la aplicación | Buenas prácticas RDS/IAM | **Descartada**: se usa un usuario de aplicación con privilegios mínimos. |

---

## 13. Correspondencia con la rúbrica

### 13.1 Evaluación práctica (80 puntos)

| Código | Criterio | Implementación / evidencia |
|---|---|---|
| **P1** | DRF, endpoints CRUD, serializers, JSON y validaciones | ViewSets de 5 recursos, serializers, validaciones y pruebas (`tests_ev4.py`). Evidencias P1. |
| **P2** | Integración frontend-backend y persistencia PostgreSQL | Consola `/admin/api-consola/`, fetch JSON + JWT, verificación en admin/psql. Evidencias P2. |
| **P3** | Arquitectura separada EC2, RDS y S3 | EC2 frontend/backend, RDS PostgreSQL, S3 + CloudFront; `settings.py` con `USE_S3`. Evidencias P3. |
| **P4** | JWT, autorización y protección de credenciales | SimpleJWT, RBAC, permisos por objeto, `.env`, `PASSWORD_HASHERS`. Evidencias P4. |
| **P5** | Ejecución y análisis de SonarQube y OWASP ZAP | `sonar-project.properties`, comando ZAP, hallazgos y comparación (§5). Evidencias P5. |
| **P6** | API Gateway con rate limit configurado y comprobado | HTTP API, throttling 2/5, prueba con 429 (§7). Evidencias P6. |
| **P7** | Cifrado, permisos y controles en RDS y S3 | RDS cifrado + SG + TLS; S3 BPA + SSE + IAM/OAC (§8–§9). Evidencias P7. |
| **P8** | CloudWatch, alarmas y respaldos de RDS | Métricas, alarma + SNS, backups 7 días, snapshot y PITR (§10–§11). Evidencias P8. |

### 13.2 Evaluación oral (20 puntos)

| Código | Tema | Dónde está la respuesta |
|---|---|---|
| **O1** | Desarrollo seguro, SAST, DAST y herramientas | §5 (comparación y hallazgos). |
| **O2** | Hash, SHA, MD5, salt y almacenamiento de contraseñas | §6. |
| **O3** | API Gateway, throttling, DDoS y seguridad de API | §7. |
| **O4** | Cifrado AWS, CloudWatch y estrategias de respaldo | §8–§11. |

### 13.3 Guion de demostración (5 minutos)

| Tiempo | Acción |
|---|---|
| 1:00 | Abrir `/admin/api-consola/`, obtener JWT, crear una categoría y mostrar la fila en la tabla; verificar en el admin o con `psql`. |
| 1:30 | Mostrar el índice de evidencias: API Gateway, RDS, S3, Security Groups y cifrado. |
| 0:30 | Mostrar SonarQube, ZAP, la alarma de CloudWatch y el snapshot de RDS. |
| 2:00 | Responder las dos preguntas orales seleccionadas por el docente. |

---

## 14. Reproducción local y verificación

```bash
# 1. Entorno
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# 2. Configuración
copy .env.example .env        # completar credenciales locales

# 3. Base de datos y datos iniciales
python manage.py migrate
python manage.py loaddata backup_usuarios.json backup_datos.json
python manage.py createsuperuser
python manage.py collectstatic --noinput
python manage.py runserver
```

| Recurso | URL |
|---|---|
| Portal | `http://127.0.0.1:8000/` |
| Admin accesible | `http://127.0.0.1:8000/admin/` |
| Consola JWT | `http://127.0.0.1:8000/admin/api-consola/` |
| Swagger UI | `http://127.0.0.1:8000/api/docs/` |
| Esquema OpenAPI | `http://127.0.0.1:8000/api/schema/` |

Verificación automatizada:

```bash
DB_ENGINE=django.db.backends.sqlite3 python manage.py check
DB_ENGINE=django.db.backends.sqlite3 python manage.py test -v 2
```

Con PostgreSQL local o RDS, cambiar `DB_ENGINE` a
`django.db.backends.postgresql` y completar `DB_*` en `.env`.

---

## 15. Limitaciones y sustituciones

- **AWS Academy:** si un servicio no está disponible (por ejemplo, un dominio
  propio para CloudFront o SNS por correo), se documenta la configuración
  equivalente y se captura la restricción. La evaluación permite sustituciones
  aprobadas por el docente.
- **API Gateway:** el throttling es un objetivo; la ráfaga puede absorber algunas
  solicitudes antes del `429`. La evidencia debe mostrar el patrón, no exigir un
  rechazo exacto en la solicitud número 6.
- **SonarQube:** si no se dispone de un servidor, se usa SonarCloud o el contenedor
  comunitario. El análisis debe ser sobre este proyecto, no sobre una aplicación
  de terceros.
- **ZAP:** se ejecuta solo sobre la URL autorizada; un escaneo activo requiere
  permiso explícito. La modalidad baseline/pasiva es suficiente para EV4.
- **Producción:** la IP pública documentada en el README corresponde al despliegue
  de la Evaluación 3 y debe redeployarse con los cambios de EV4 antes de la
  defensa. Verificar `systemctl status gunicorn`, `nginx -t` y la conectividad a
  RDS.
- **Accesibilidad:** el panel cumple WCAG 2.2 AA; es un extra de calidad y no
  reemplaza ningún criterio de EV4.

---

## 16. Referencias oficiales

- Django — Deployment checklist: <https://docs.djangoproject.com/en/stable/howto/deployment/checklist/>
- Django — Settings: <https://docs.djangoproject.com/en/stable/topics/settings/>
- Django — Password management: <https://docs.djangoproject.com/en/stable/topics/auth/passwords/>
- Django REST Framework — Authentication: <https://www.django-rest-framework.org/api-guide/authentication/>
- Django REST Framework — Throttling: <https://www.django-rest-framework.org/api-guide/throttling/>
- SimpleJWT: <https://django-rest-framework-simplejwt.readthedocs.io/>
- Amazon API Gateway — HTTP API vs REST API: <https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html>
- Amazon API Gateway — Throttling: <https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-request-throttling.html>
- Amazon RDS — Encryption: <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html>
- Amazon RDS — Automated backups: <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html>
- Amazon RDS — Snapshots: <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_CreateSnapshot.html>
- Amazon S3 — Block Public Access: <https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html>
- Amazon S3 — Server-side encryption: <https://docs.aws.amazon.com/AmazonS3/latest/userguide/serv-side-encryption.html>
- Amazon S3 — Presigned URLs: <https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html>
- CloudFront — Origin Access Control: <https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html>
- Amazon CloudWatch — Alarms: <https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html>
- AWS Shield: <https://docs.aws.amazon.com/waf/latest/developerguide/ddos-overview.html>
- AWS WAF: <https://docs.aws.amazon.com/waf/latest/developerguide/what-is-aws-waf.html>
- OWASP ZAP: <https://www.zaproxy.org/docs/>
- SonarQube: <https://docs.sonarsource.com/sonarqube/latest/>
- OWASP Password Storage Cheat Sheet: <https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html>
- OWASP XSS Prevention Cheat Sheet: <https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html>

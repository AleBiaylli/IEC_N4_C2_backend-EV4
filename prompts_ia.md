# Registro de Apoyo con Herramientas de Inteligencia Artificial (IA)

**Proyecto:** BuildCorp - Sistema de Alquiler y Control de Herramientas (BuildCorp) 
**Estudiante:** Alexander Biaylli Lagos Allilef  
**Sección:** IEC_N4_C2  
**Herramienta Utilizada:** Gemini AI (Google)  

---

## PARTE 1: FASE DE DESARROLLO LOCAL Y LÓGICA BACKEND

### Bloque 1: Inicialización, Modelo de Datos y Arquitectura General del Proyecto BuildCorp

* **Prompt 1:**
  > *"Soy del proyecto 4 BuildCorp. Genérame el sistema en base a todo el proyecto anterior, obviamente modificando todo: serializadores, plantillas, administrador, URLs, URLs de la API, modelos, vistas y configuración, configurando la nueva base de datos y manteniendo las funciones de este pero adaptado al proyecto BuildCorp."*

* **Respuesta de la IA:**
  * Adaptación integral de la arquitectura Django 4.x y Django REST Framework (DRF) para la gestión de flota y arriendos en la industria de la construcción.
  * Diseño del modelo de datos relacional en Tercera Forma Normal (3NF): `CustomUser` (Control de Acceso Basado en Roles - RBAC), `Contratista`, `CategoriaHerramienta`, `Herramienta`, `Alquiler`, `Mantenimiento` y `CarroItem`.
  * Configuración de la capa de autenticación, control de acceso por roles (`ADMIN` y `CONTRATISTA`), puntos de entrada de la API RESTful y plantillas HTML adaptables diseñadas con Bootstrap 5.

---

### Bloque 2: Control de Acceso por Roles (RBAC), Permisos y Dashboard de Monitoreo

* **Prompt 2:**
  > *"Configura los permisos del sistema según el estado de sesión y rol:*
  >
  > *"Usuario no iniciado sesión (anónimo): Solo puede visualizar el catálogo. Si intenta solicitar una herramienta, debe ser redirigido a iniciar sesión.*
  >
  > *"Usuario Contratista: Puede ver el catálogo, su carrito de compras, realizar y firmar el contrato al solicitar herramientas y pagar. Puede ver sus solicitudes y contratos activos, devolver herramientas y cancelar contratos. No puede ver ni acceder al panel de control y monitoreo.*
  >
  > *"Usuario Administrador: Puede ver el panel de control y monitoreo con visualización del total de herramientas, disponibles, en uso y contratistas morosos/bloqueados en un gráfico integrado que se actualiza dinámicamente con cada cambio. Puede verificar morosidades y bloqueos, programar mantenimientos, ver catálogo y solicitar herramientas, ingresar al panel administrativo de Django para registrar herramientas en mantenimiento (preventivo o correctivo) y acceder a la documentación OpenAPI Docs."*

* **Respuesta de la IA:**
  * Implementación de decoradores `@login_required` y verificación de roles (`user.role == 'ADMIN'` vs `user.role == 'CONTRATISTA'`) en la capa de vistas.
  * Restricción de acceso al Dashboard mediante redirección automática si un Contratista intenta ingresar a las URLs del panel de monitoreo.
  * Desarrollo del Dashboard de Supervisión con indicadores clave de rendimiento (KPIs) e integración de un gráfico interactivo (Chart.js) que procesa en tiempo real los contadores de inventario (`DISPONIBLE`, `EN_USO`, `MANTENIMIENTO`) y estados de morosidad.
  * Habilitación de rutas protegidas para la documentación OpenAPI (Swagger / ReDoc) accesible por administradores.

---

### Bloque 3: Optimización del ORM y Resolución del Error `VariableDoesNotExist`

* **Prompt 3:**
  > *"Puedes verificar mi_carro.html y views.py" debido a la falla de renderizado de la categoría de la herramienta."*

* **Respuesta de la IA:**
  * Diagnóstico del origen de la excepción de variable no encontrada (`VariableDoesNotExist`), provocada por la evaluación diferida de claves foráneas en las plantillas de Django.
  * Optimización de consultas a la base de datos PostgreSQL aplicando `.select_related('categoria')` en las vistas `mi_carro_view` y `pago_web_view`, garantizando la precarga de datos de la categoría y eliminando el problema de consultas múltiples recurrentes (problema $N+1$).

---

### Bloque 4: Lógica Dinámica de Inventario, Conteo de Stock y Control de Estados

* **Prompt 4:**
  > *"Al hacer un contrato de una herramienta funciona, pero cuando hay más de la misma herramienta aparece como no disponible como si fuera una sola. Además, cuando dejamos una herramienta en mantenimiento, no aparece en mantenimiento y no se actualiza a no disponible en el catálogo."*
  >
  > *"Puedes verificar catalogo.html también."*
  >
  > *"Puedes mostrarme el bloque modificado en views.py"*

* **Respuesta de la IA:**
  * Rediseño de la vista `catalogo_herramientas_web` en `views.py` para calcular la disponibilidad real de inventario (`stock_disponible`) contando únicamente las unidades físicas en estado `'DISPONIBLE'`.
  * Actualización de la plantilla `catalogo.html` mediante etiquetas distintivas visuales e interactivas que diferencian entre:
    * **Disponible (Inventario: N):** Distintivo verde con botón de solicitud de arriendo habilitado.
    * **En Mantenimiento:** Distintivo amarillo con aviso de revisión y botón deshabilitado.
    * **Sin Stock / En Uso:** Distintivo rojo indicando equipo agotado.
  * Implementación de la asignación atómica de unidades por cantidad en la vista de procesamiento de solicitud (`procesar_checkout_html`).

---

### Bloque 5: Integración y Simulación de Pasarela de Pago Webpay / Transbank

* **Prompt 5:**
  > *"Agrega la simulación de pago con Webpay Transbank en el carrito antes de generar la firma digital del contrato de alquiler. Necesitamos que valide el pago, procese la orden y redirija a la confirmación del préstamo."*

* **Respuesta de la IA:**
  * Implementación de la vista de checkout y pasarela de pago simulando la SDK de Transbank Webpay Plus (`tbk_token`, redirección de retorno y respuesta de transacción aprobada).
  * Creación atómica de los registros en la tabla `Alquiler` al recibir el token de respuesta, generando la firma digital hash del contrato, actualizando el estado de la herramienta a `'EN_USO'` y vaciando el carrito activo (`CarroItem`).

---

### Bloque 6: Automatización de Negocio mediante Señales de Django (Sincronización Automática)

* **Prompt 6:**
  > *"coloqué en mantenimiento dos herramientas en el panel administrativo, pero solo marca 2 en mantención en el gráfico cuando puse 2 más."*
  >
  > *"La idea es no estar actualizando a cada rato con archivos JSON."*
  >

* **Respuesta de la IA:**
  * Implementación de la señal de Django (`@receiver(post_save, sender=Mantenimiento)`) al final del archivo `api/models.py`. Cada vez que se crea un registro de mantención en la tabla `Mantenimiento`, el estado del equipo cambia automáticamente a `MANTENIMIENTO`.
  * Aclaración conceptual indicando que las señales ejecutan lógica directa en Python sin modificar la estructura del esquema en la base de datos PostgreSQL, por lo que no es necesario ejecutar comandos de migración (`makemigrations` o `migrate`).

---

## PARTE 2: FASE DE DESPLIEGUE EN AWS EC2 Y PRODUCCIÓN

### Bloque 7: Configuraciones e Instalación en la Instancia AWS EC2 (Servidores, Base de Datos, Carga de Datos y Web Server)

* **Prompt 7:**
  > *"¿Puedes juntarme los comandos correspondientes para descargar el repositorio al servidor de Amazon AWS EC2, instalar todas las dependencias que corresponden, conectar con la base de datos PostgreSQL, activar el entorno virtual, configurar la carpeta `/var/www/buildcorp`, los permisos, la creación del superusuario, la carga y población de datos desde `backup_datos.json` y `backup_usuarios.json`, y por último la instalación y configuración de Gunicorn y Nginx?"*

* **Respuesta de la IA:**
  * Guía paso a paso para el aprovisionamiento completo en Ubuntu Server 22.04 LTS en AWS EC2:
    1. **Estructura y Permisos:** Creación del directorio `/var/www/buildcorp` y asignación de permisos de usuario (`sudo chown -R ubuntu:www-data /var/www/buildcorp`).
    2. **Clonación y Entorno Virtual:** Clonado del repositorio oficial en GitHub, creación del entorno virtual `.venv`, activación (`source .venv/bin/activate`) e instalación de dependencias vía `pip install -r requirements.txt`.
    3. **Base de Datos PostgreSQL:** Configuración e instalación de PostgreSQL, creación de la base de datos `buildcorp_db`, usuario y credenciales en `settings.py`.
    4. **Migraciones y Poblamiento:** Ejecución de `python manage.py migrate`, carga de fixtures iniciales `python manage.py loaddata backup_usuarios.json backup_datos.json` y creación interactiva del superusuario.
    5. **Servidor de Aplicaciones y Web Proxy:** Creación del archivo de servicio `gunicorn.service` administrado por `systemctl`, instalación y configuración de Nginx (`/etc/nginx/sites-available/buildcorp`) como proxy inverso redirigiendo la IP pública al socket de Gunicorn en el puerto 80.

---

### Bloque 8: Sincronización del Repositorio Git y Resolución de Conflictos en la Instancia EC2

* **Prompt 8:**
  > *"Entonces para activar el entorno virtual (env). En el servidor, ir primero al directorio `cd /var/www/buildcorp`, luego activar el entorno con `source .venv/bin/activate`, descartar o verificar cambios con `git checkout -- <archivo>`, descargar el código actualizado desde GitHub con `git pull origin main`, y por último reiniciar el servicio de aplicaciones con `sudo systemctl restart gunicorn`"*

* **Respuesta de la IA:**
  * Diagnóstico del bloqueo en la sincronización de Git causado por modificaciones locales temporales realizadas en el servidor en la nube.
  * Confirmación de la secuencia de comandos ejecutados en la consola remota SSH de la instancia Ubuntu EC2:
    1. Acceso al directorio raíz de la aplicación: `cd /var/www/buildcorp`
    2. Activación del entorno virtual de Python: `source .venv/bin/activate`
    3. Descarte de cambios locales no deseados en modelos y plantillas: `git checkout -- api/models.py`
    4. Sincronización e incorporación del código desde GitHub: `git pull origin main`
    5. Reinicio del servicio WSGI para aplicar los cambios en producción: `sudo systemctl restart gunicorn`

---

# PARTE 3: FASE EV4 - SEGURIDAD, INTEGRACIÓN Y AWS

Esta sección documenta las recomendaciones de IA utilizadas para la Evaluación
N.º 4, su contraste con documentación oficial y la decisión de aplicarlas o
descartarlas. El objetivo es cumplir el requisito de "Uso de IA" del informe:
al menos dos recomendaciones obtenidas, validadas y justificadas.

### Bloque 9: Gestión de secretos y configuración reproducible

* **Prompt 9:**
  > *"Revisa mi settings.py de Django. Tengo la SECRET_KEY, la contraseña de PostgreSQL y DEBUG=True escritos en el código. Recomiéndame cómo sacarlos del repositorio sin romper el despliegue en EC2"*

* **Recomendación de la IA:**
  * Mover `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, credenciales de PostgreSQL y variables de AWS a variables de entorno.
  * Usar un archivo `.env` local ignorado por Git y un `.env.example` versionado con valores de ejemplo.
  * En producción, preferir AWS Systems Manager Parameter Store o AWS Secrets Manager en lugar de un `.env` en disco; el `.env` queda solo para desarrollo.
  * Fallar al arrancar si `DJANGO_DEBUG=False` y falta `DJANGO_SECRET_KEY` o `DJANGO_ALLOWED_HOSTS`.

* **Validación con documentación oficial:**
  * Django Deployment Checklist: <https://docs.djangoproject.com/en/stable/howto/deployment/checklist/> (SECRET_KEY, DEBUG, ALLOWED_HOSTS, HTTPS).
  * Django Settings: <https://docs.djangoproject.com/en/stable/topics/settings/> (lectura de variables de entorno).
  * AWS Secrets Manager: <https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html>.

* **Aplicación en el proyecto:**
  * `settings.py` ahora lee todo desde el entorno y usa `python-dotenv` solo en desarrollo.
  * Se crearon `.env.example` y `.gitignore`; `.env` no se versiona.
  * `requirements.txt` quedó en UTF-8 y con las dependencias reales (`simplejwt`, `drf-spectacular`, `psycopg2-binary`, `gunicorn`, `django-storages`, `boto3`, `whitenoise`).

### Bloque 10: JWT, autorización y consumo desde el frontend

* **Prompt 10:**
  > *"Mi frontend usa formularios y sesión de Django, se exige integración con JSON y JWT. ¿Cómo agrego una consola que obtenga el token, haga CRUD real y no rompa el diseño personalizado accesible del admin?"*

* **Recomendación de la IA:**
  * Mantener las plantillas y el CSS existentes; agregar una página nueva dentro del admin que consuma la API con `fetch`.
  * Obtener `access` y `refresh` desde `/api/v1/auth/token/`, guardar el access en `sessionStorage` y enviarlo en `Authorization: Bearer`.
  * Renovar el access con el refresh token ante un `401`.
  * Renderizar los datos con `textContent` (no `innerHTML`) para evitar XSS.
  * Ordenar los autenticadores de DRF con JWT primero, para que una cookie de sesión activa no fuerce la validación CSRF cuando se envía un Bearer token.

* **Validación con documentación oficial:**
  * SimpleJWT: <https://django-rest-framework-simplejwt.readthedocs.io/> (tokens, refresh, header `Bearer`).
  * DRF Authentication: <https://www.django-rest-framework.org/api-guide/authentication/> (orden de autenticadores y CSRF con SessionAuthentication).
  * OWASP XSS Prevention: <https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html>.

* **Aplicación en el proyecto:**
  * Página `/admin/api-consola/` con formulario de token, CRUD de categorías y lectura de herramientas.
  * Endpoints complementarios reales: `/api/v1/carro/`, `/api/v1/checkout/`, `/api/v1/mis-alquileres/` y `/api/v1/alquileres/<id>/estado/`.
  * Pruebas automatizadas en `api/tests_ev4.py` (11 casos) que verifican JWT, permisos, CRUD, carro, checkout y devolución.

### Bloque 11: Rate limiting, RDS, S3 y monitoreo

* **Prompt 11:**
  > *"Necesito API Gateway con 2 solicitudes por segundo y ráfaga 5, RDS PostgreSQL separado y cifrado, S3 privado con SSE, CloudWatch con alarma y respaldos RDS. ¿Qué configuración mínima demuestra cada control"*

* **Recomendación de la IA:**
  * API Gateway HTTP API con integración privada hacia la EC2 del backend y throttling por etapa/ruta: rate 2, burst 5; probar con ráfaga de 10 solicitudes y capturar los `429`.
  * RDS PostgreSQL en subred privada, Security Group que solo acepte 5432 desde el Security Group del backend, cifrado en reposo al crear la instancia y `sslmode=require` en Django.
  * S3 con Block Public Access, SSE-S3 o SSE-KMS, IAM mínimo y distribución de estáticos con CloudFront + Origin Access Control (o URLs prefirmadas para archivos privados).
  * CloudWatch: alarma sobre `CPUUtilization` de la EC2 con notificación SNS; retención de logs del backend.
  * RDS: backups automáticos con retención de 7 días y snapshot manual antes de cambios; explicar que RDS no tiene un parámetro nativo de "cada 7 horas" y que se puede lograr con EventBridge Scheduler + Lambda.

* **Validación con documentación oficial:**
  * API Gateway throttling: <https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-request-throttling.html>.
  * RDS encryption: <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html>.
  * S3 Block Public Access: <https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html>.
  * CloudWatch alarms: <https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html>.
  * RDS backups: <https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html>.

* **Aplicación en el proyecto:**
  * La configuración, comandos de AWS CLI y capturas esperadas se documentan en `docs/INFORME_EV4.md` y `docs/EVIDENCIAS_EV4.md`.
  * El backend incluye `sslmode` configurable, almacenamiento S3 opcional (`USE_S3=True`), WhiteNoise como respaldo y logging a consola para CloudWatch.

### Bloque 12: Recomendaciones descartadas y justificación

* **Recomendación descartada 1:** "Desactiva CSRF para simplificar las pruebas de la API".
  * **Motivo del descarte:** la API ya usa JWT para clientes externos; desactivar CSRF debilitaría el admin y la autenticación por sesión. Se mantuvo CSRF y se ordenaron los autenticadores para que el Bearer token tenga prioridad.
* **Recomendación descartada 2:** "Guarda el JWT en `localStorage` para que no se pierda al cerrar la pestaña".
  * **Motivo del descarte:** `localStorage` es accesible desde cualquier script y aumenta el impacto de un XSS. Se usó `sessionStorage`, que se borra al cerrar la pestaña, y se renderiza con `textContent`.
* **Recomendación descartada 3:** "Usa el usuario `postgres` con la misma contraseña para la aplicación".
  * **Motivo del descarte:** RDS debe usar un usuario de aplicación con privilegios mínimos; el usuario administrador se reserva para tareas de mantenimiento. La contraseña se gestiona fuera del repositorio.
 ### Bloque 13: Redacción

 * **Prompt 12:**
  > *"Ya teniendo todo esto puedes redactame el informe"*
  
* **Respuesta de la IA:**
    * Utilizando la plantilla que enviaste, he generado el informe según lo que pide las instrucciones.

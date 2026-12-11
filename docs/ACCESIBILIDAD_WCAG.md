# Accesibilidad del panel de administración BuildCorp (WCAG 2.2 AA)

**Proyecto:** IEC_N4_C2_backend · BuildCorp AWS
**Componente:** Panel de administración personalizado sobre Django Admin
**Nivel objetivo:** WCAG 2.2, nivel AA
**Última revisión:** diciembre de 2026
**Ruta interna:** `/admin/`
**Declaración pública:** `/admin/accesibilidad/`

---

## 1. Objetivo y alcance

El panel reemplaza la apariencia por defecto de Django Admin por una interfaz
propia, sin instalar paneles independientes ni temas de terceros. Se conserva
toda la funcionalidad nativa:

- Inicio de sesión, cierre de sesión y cambio de contraseña.
- Listados con búsqueda, filtros, ordenamiento, paginación y acciones masivas.
- Formularios de alta, edición, borrado y confirmaciones.
- Permisos y roles del sistema (`is_staff`, `is_superuser`, permisos por modelo).
- Registro de actividad reciente.
- Editor de relaciones, selectores de fecha y widgets nativos de Django.

Quedan fuera del alcance de este documento la accesibilidad del portal público,
la API REST y los procesos de infraestructura AWS. El panel es la superficie
evaluada aquí.

---

## 2. Arquitectura de la implementación

| Archivo | Función |
| --- | --- |
| `templates/admin/base.html` | Estructura base: `lang="es"`, regiones semánticas, enlaces de salto, barra de accesibilidad, mensajes `aria-live`, pie de página y sprite SVG. |
| `templates/admin/base_site.html` | Marca BuildCorp y encabezado del panel. |
| `templates/admin/index.html` | Centro de control con indicadores, alertas, accesos rápidos, módulos, actividad reciente y promoción de accesibilidad. |
| `templates/admin/login.html` | Inicio de sesión accesible, resumen de errores y control para mostrar u ocultar la contraseña. |
| `templates/admin/accesibilidad.html` | Declaración pública de accesibilidad y guía de uso. |
| `templates/admin/a11y_toolbar.html` | Barra de preferencias: tamaño de texto, alto contraste, tema oscuro y movimiento reducido. |
| `templates/admin/app_list.html` | Módulos y modelos con encabezados, tablas descriptivas y enlaces con contexto. |
| `templates/admin/nav_sidebar.html` | Navegación lateral con filtro etiquetado y control `aria-expanded`. |
| `templates/admin/search_form.html` | Buscador del listado con etiqueta visible y región de búsqueda. |
| `templates/admin/change_list_results.html` | Tabla de resultados con `caption`, encabezados de columna y `aria-sort`. |
| `static/admin/css/buildcorp-admin.css` | Diseño, tokens de color, temas claro/oscuro, alto contraste, escalado de texto, reflow, foco, impresión y `forced-colors`. |
| `static/admin/js/buildcorp-admin.js` | Persistencia de preferencias, anuncios `aria-live`, control de tema, contraste, movimiento, tamaño de texto y mejoras de formularios. |
| `api/templatetags/admin_extras.py` | Métricas del dashboard, iconos, descripciones de modelos y formato CLP. |
| `api/admin_views.py` | Vista pública de la declaración de accesibilidad. |
| `api/admin.py` | Personalización de modelos, acciones y badges de estado con clases accesibles. |
| `api/tests_admin_accesibilidad.py` | Pruebas de humo y accesibilidad del panel. |

Los overrides están en `templates/admin/` (raíz del proyecto) porque
`django.contrib.admin` se resuelve antes que las plantillas de la app `api`.
Dentro de cada bloque se conservan los identificadores y scripts que Django
necesita (`#nav-sidebar`, `#toggle-nav-sidebar`, `#nav-filter`, `#result_list`,
`#changelist-form`).

### Ruta pública

La declaración se registra **antes** de `path('admin/', admin.site.urls)` en
`IEC_N4_C2_backend/urls.py`:

```python
path('admin/accesibilidad/', accesibilidad_admin, name='admin_accesibilidad'),
path('admin/', admin.site.urls),
```

Así puede consultarse sin iniciar sesión, algo relevante para cumplir el
principio de información y transparencia.

---

## 3. Funcionalidades de accesibilidad

### 3.1 Estructura y navegación

- Enlaces de salto al contenido principal y a la barra de accesibilidad; en las
  vistas con barra lateral se agrega el salto a la navegación. El dashboard y
  el inicio de sesión ocultan ese enlace porque no renderizan la barra lateral
  y su destino no existiría.
- Regiones `header`, `nav`, `main` y `footer` con nombres accesibles.
- Un único `<h1>` por página y jerarquía de encabezados sin saltos.
- Migas de pan con `aria-current="page"`.
- Enlace activo del menú lateral marcado con `aria-current="page"`.
- La tabla de resultados incluye `<caption>`, `scope="col"` y `aria-sort`
  cuando corresponde.
- Los formularios usan `<fieldset>`, `<legend>`, etiquetas asociadas y ayudas
  vinculadas con `aria-describedby`.

### 3.2 Barra de accesibilidad

Disponible en todas las páginas, incluso en el inicio de sesión:

| Control | Acción | Persistencia |
| --- | --- | --- |
| `A−` / `A+` | Disminuye o aumenta el texto entre 90 % y 160 %. | `buildcorp.a11y.font` |
| `↺` | Restablece el texto al 100 %. | `buildcorp.a11y.font` |
| Alto contraste | Paleta negra, texto blanco y enlaces amarillos. | `buildcorp.a11y.contrast` |
| Tema oscuro | Alterna tema claro y oscuro. | `theme` (clave de Django) |
| Reducir movimiento | Desactiva transiciones y animaciones no esenciales. | `buildcorp.a11y.motion` |
| Accesibilidad | Abre la declaración pública. | — |

Cada cambio se anuncia mediante una región `aria-live="polite"`. Las
preferencias se aplican antes del primer pintado mediante un script en el
`<head>`, evitando destellos y respetando la configuración guardada.

El panel también respeta las preferencias del sistema:

- `prefers-color-scheme: dark` para el tema automático.
- `prefers-reduced-motion: reduce` para desactivar animaciones.
- `forced-colors: active` para el modo de alto contraste de Windows.

### 3.3 Formularios

- Etiquetas visibles y asociadas a cada control.
- Marca textual y visual de campos obligatorios.
- Resumen de errores en el inicio de sesión con enlaces a cada campo y foco
  inicial en el resumen.
- Errores de formulario vinculados con `aria-describedby` y `aria-invalid`.
- Ayudas de campo asociadas al control correspondiente.
- Botón para mostrar u ocultar la contraseña con `aria-pressed`.
- No se bloquea el pegado ni los gestores de contraseñas.

### 3.4 Movimiento, texto y reflow

- El texto puede ampliarse hasta el 160 % desde la barra y hasta el 200 % con
  el zoom del navegador sin pérdida de contenido.
- El diseño usa `rem`, `clamp()` y rejillas flexibles; no fija anchos mínimos
  mayores que la ventana.
- A 320 px de ancho el contenido se reorganiza en una columna y las tablas
  permanecen desplazables horizontalmente dentro de un contenedor.
- No hay contenido que parpadee más de tres veces por segundo ni animaciones
  automáticas indispensables.

### 3.5 Mensajes y estados

- Los mensajes de Django se muestran en una región `role="status"` con
  `aria-live="polite"`.
- Los estados de las insignias se comunican con texto (por ejemplo,
  `DISPONIBLE`, `BLOQUEADO / MOROSO`), no solo con color.
- Los enlaces se distinguen del texto por subrayado.
- Las alertas del dashboard incluyen el número y una descripción textual.

---

## 4. Matriz de conformidad WCAG 2.2 nivel AA

La siguiente matriz resume los criterios aplicables al panel. Los criterios no
listados corresponden a contenidos que el panel no ofrece (audio, video,
CAPTCHA, contenido en movimiento esencial, etc.).

### 4.1 Perceptible

| Criterio | Nivel | Implementación |
| --- | --- | --- |
| 1.1.1 Contenido no textual | A | Iconos decorativos con `aria-hidden="true"`; controles con nombre accesible; sin imágenes portadoras de información sin alternativa. |
| 1.3.1 Información y relaciones | A | Regiones semánticas, encabezados jerárquicos, listas, tablas con `caption` y `th`, `fieldset`/`legend` en formularios. |
| 1.3.2 Secuencia significativa | A | El orden del DOM coincide con el orden visual y de lectura; la barra lateral se ubica antes del contenido principal. |
| 1.3.4 Orientación | AA | No se restringe la orientación vertical u horizontal. |
| 1.3.5 Identificar el propósito de entrada | AA | Campos con etiquetas explícitas y `autocomplete` en credenciales cuando el navegador lo admite. |
| 1.4.1 Uso del color | A | Estados con texto además de color; enlaces subrayados; errores con texto y borde. |
| 1.4.3 Contraste (mínimo) | AA | Todos los pares de texto medidos superan 4.5:1 (ver sección 5). |
| 1.4.4 Cambio de tamaño del texto | AA | Escalado propio de 90 % a 160 % y soporte de zoom hasta 200 %. |
| 1.4.10 Reajuste | AA | Diseño fluido sin desplazamiento horizontal de página a 320 px; tablas con contenedor desplazable. |
| 1.4.11 Contraste no textual | AA | Bordes, foco y controles superan 3:1; el foco usa un contorno de alto contraste con sombra adicional. |
| 1.4.12 Espaciado del texto | AA | Sin alturas fijas que recorten texto; interlineado 1.6 y separación flexible. |
| 1.4.13 Contenido en hover o focus | AA | La información adicional se mantiene visible y no tapa contenido esencial; no hay tooltips dependientes solo del puntero. |

### 4.2 Operable

| Criterio | Nivel | Implementación |
| --- | --- | --- |
| 2.1.1 Teclado | A | Todos los controles nativos son alcanzables y operables con teclado. |
| 2.1.2 Sin trampas de teclado | A | No se capturan teclas de forma global; el foco puede salir de cualquier componente. |
| 2.2.2 Pausar, detener, ocultar | A | No hay contenido en movimiento automático ni actualizaciones que deban pausarse. |
| 2.3.1 Tres destellos | A | No hay destellos. |
| 2.4.1 Evitar bloques | A | Enlaces de salto al contenido, a la navegación y a las preferencias. |
| 2.4.2 Título de página | A | Cada vista define un `<title>` descriptivo con la sección y la marca. |
| 2.4.3 Orden del foco | A | El orden de tabulación sigue la estructura del documento. |
| 2.4.4 Propósito de los enlaces | A | Enlaces con texto comprensible; los enlaces compactos usan `aria-label` o `aria-describedby`. |
| 2.4.5 Múltiples vías | AA | Dashboard, barra lateral, migas de pan, búsqueda y actividad reciente. |
| 2.4.6 Encabezados y etiquetas | AA | Encabezados descriptivos y etiquetas visibles en formularios y buscador. |
| 2.4.7 Foco visible | AA | Contorno de 3 px, desplazamiento de 2 px y sombra de refuerzo en todos los controles. |
| 2.4.11 Foco no oculto (mínimo) | AA | La cabecera no es fija; la barra lateral es un hermano del contenido y el desplazamiento usa `scroll-padding-top`. |
| 2.5.5 Tamaño del objetivo (mejorado) | AAA | La mayoría de los controles alcanza 44 × 44 px; se declara como mejora, no como base AA. |
| 2.5.7 Movimientos de arrastre | AA | No se exige arrastrar; las acciones usan botones, casillas y enlaces. |
| 2.5.8 Tamaño del objetivo (mínimo) | AA | Controles interactivos de al menos 24 × 24 px; los botones principales usan 44 px de alto. |

### 4.3 Comprensible

| Criterio | Nivel | Implementación |
| --- | --- | --- |
| 3.1.1 Idioma de la página | A | `<html lang="es">` y textos en español. |
| 3.2.1 Al recibir el foco | A | El foco no cambia de contexto ni abre ventanas automáticamente. |
| 3.2.2 Al recibir entradas | A | No se envían formularios ni se navega al cambiar un campo sin confirmación. |
| 3.2.3 Navegación coherente | AA | Cabecera, barra lateral, migas y pie mantienen el mismo orden en todas las vistas. |
| 3.2.4 Identificación coherente | AA | La marca, los controles de sesión y las preferencias aparecen en el mismo lugar. |
| 3.3.1 Identificación de errores | A | Errores descritos con texto y asociados al campo; resumen en el inicio de sesión. |
| 3.3.2 Etiquetas o instrucciones | A | Etiquetas visibles y ayudas contextuales en formularios. |
| 3.3.3 Sugerencia ante errores | AA | Los mensajes de validación de Django indican qué corregir. |
| 3.3.4 Prevención de errores | AA | Confirmación explícita antes de eliminar; los formularios conservan los datos ingresados ante un error. |
| 3.3.7 Entrada redundante | AA | Los datos ya conocidos no se solicitan de nuevo en el mismo flujo; el navegador puede autocompletar credenciales. |
| 3.3.8 Autenticación accesible (mínimo) | AA | No hay pruebas cognitivas ni se bloquea el pegado; se admiten gestores de contraseñas. |

### 4.4 Robusto

| Criterio | Nivel | Implementación |
| --- | --- | --- |
| 4.1.2 Nombre, función, valor | A | Controles nativos y ARIA correcta: `aria-pressed`, `aria-expanded`, `aria-current`, `aria-sort`, `aria-describedby`. |
| 4.1.3 Mensajes de estado | AA | Regiones `aria-live` para mensajes de Django, preferencias y contraseña. |

---

## 5. Contraste medido

Los valores se calcularon con la fórmula de luminancia relativa de WCAG 2.2.
Todos los pares de texto cumplen el mínimo AA de 4.5:1.

| Tema | Uso | Colores (texto / fondo) | Relación | Resultado |
| --- | --- | --- | --- | --- |
| Claro | Texto principal | `#16233b` / `#f2f6fb` | 14.47:1 | AA |
| Claro | Texto atenuado | `#495a74` / `#f2f6fb` | 6.45:1 | AA |
| Claro | Texto atenuado sobre tarjeta | `#495a74` / `#ffffff` | 7.00:1 | AA |
| Claro | Enlaces | `#0b4f8a` / `#f2f6fb` | 7.74:1 | AA |
| Claro | Botón primario | `#ffffff` / `#0b4a75` | 9.33:1 | AA |
| Claro | Acento de cabecera | `#f2b544` / `#08243d` | 8.62:1 | AA |
| Claro | Texto de cabecera | `#ffffff` / `#08243d` | 15.79:1 | AA |
| Claro | Insignia de éxito | `#146c43` / `#e3f4ea` | 5.65:1 | AA |
| Claro | Insignia de peligro | `#a51f2d` / `#fdecee` | 6.50:1 | AA |
| Claro | Insignia de advertencia | `#7a4b00` / `#fff3d6` | 6.72:1 | AA |
| Claro | Insignia de información | `#0b5c8a` / `#e4f2fb` | 6.32:1 | AA |
| Oscuro | Texto principal | `#f1f6fd` / `#0c1523` | 16.86:1 | AA |
| Oscuro | Texto atenuado | `#c2cfe2` / `#14213a` | 10.18:1 | AA |
| Oscuro | Enlaces | `#9ed2ff` / `#0c1523` | 11.43:1 | AA |
| Oscuro | Botón primario | `#ffffff` / `#1b6aa5` | 5.75:1 | AA |
| Oscuro | Insignia de éxito | `#6fdc9b` / `#0f3323` | 8.16:1 | AA |
| Oscuro | Insignia de peligro | `#ff9da8` / `#3d1419` | 8.11:1 | AA |
| Oscuro | Insignia de advertencia | `#ffd17d` / `#3a2a07` | 9.69:1 | AA |
| Oscuro | Insignia de información | `#9ed7ff` / `#0d2c42` | 9.35:1 | AA |
| Claro | Botón del hero | `#073553` / `#f3f3f3` | 11.52:1 | AA |
| Claro | Enlace de alerta (peligro) | `#0b4f8a` / `#fdecee` | 7.36:1 | AA |
| Claro | Enlace de alerta (advertencia) | `#0b4f8a` / `#fff3d6` | 7.62:1 | AA |
| Claro | Miga de pan (página actual) | `#16233b` / `#e8eef7` | 13.46:1 | AA |
| Claro | Miga de pan (secundaria) | `#495a74` / `#e8eef7` | 6.01:1 | AA |
| Claro | Texto sobre relleno de éxito | `#ffffff` / `#146c43` | 6.45:1 | AA |
| Oscuro | Botón del hero | `#124d7b` / `#f3f3f3` | 7.97:1 | AA |
| Oscuro | Enlace de alerta (peligro) | `#9ed2ff` / `#3d1419` | 9.99:1 | AA |
| Oscuro | Enlace de alerta (advertencia) | `#9ed2ff` / `#3a2a07` | 8.66:1 | AA |
| Oscuro | Miga de pan (página actual) | `#f1f6fd` / `#1c2d49` | 12.72:1 | AA |
| Oscuro | Miga de pan (secundaria) | `#c2cfe2` / `#1c2d49` | 8.76:1 | AA |
| Oscuro | Texto sobre relleno de peligro | `#ffffff` / `#b3333f` | 6.07:1 | AA |
| Oscuro | Texto sobre relleno de advertencia | `#ffffff` / `#8a5a00` | 5.93:1 | AA |
| Oscuro | Texto sobre relleno de información | `#ffffff` / `#1b6aa5` | 5.75:1 | AA |
| Alto contraste | Texto | `#ffffff` / `#000000` | 21.00:1 | AAA |
| Alto contraste | Enlaces | `#ffff66` / `#000000` | 19.75:1 | AAA |
| Alto contraste | Acento | `#ffff00` / `#000000` | 19.56:1 | AAA |
| Alto contraste | Éxito | `#7dff9c` / `#000000` | 16.66:1 | AAA |
| Alto contraste | Botón del hero | `#000000` / `#f3f3f3` | 18.93:1 | AAA |
| Alto contraste | Epígrafe/promoción | `#ffd166` / `#000000` | 14.56:1 | AAA |

Los componentes de interfaz (bordes de campos, botones, foco y controles)
superan la relación mínima de 3:1 exigida por 1.4.11.

### 5.1 Tokens de color y rellenos sólidos

Los controles que combinan fondo sólido con texto blanco usan tokens de
relleno independientes de los tokens de texto:

| Token | Uso |
| --- | --- |
| `--bc-fill-success` / `--bc-fill-success-hover` | Botones de alta, envío principal, iconos de éxito. |
| `--bc-fill-danger` / `--bc-fill-danger-hover` | Acciones destructivas e iconos de error. |
| `--bc-fill-warning` | Iconos de advertencia. |
| `--bc-fill-info` | Iconos informativos de los mensajes. |
| `--bc-on-fill` | Texto e iconos sobre cualquiera de los rellenos anteriores (`#ffffff`). |

Los tokens de texto (`--bc-success`, `--bc-danger`, etc.) se aclaran en el tema
oscuro para mantener el contraste sobre fondos oscuros; por eso no deben usarse
como fondo de un control con texto blanco. Los rellenos conservan su luminosidad
en ambos temas y siempre se acompañan de `--bc-on-fill`.

Los tokens del tema claro se declaran en el selector
`:root, html[data-theme="light"]`. Django 6.1 declara sus variables en
`html[data-theme="light"], :root`; igualar la especificidad evita que las
variables nativas (por ejemplo `--breadcrumbs-bg`) sobrescriban las de
BuildCorp cuando el tema claro se fija manualmente.

---

## 6. Atajos y ayudas de teclado

| Acción | Teclas |
| --- | --- |
| Avanzar o retroceder entre controles | `Tab` / `Shift` + `Tab` |
| Activar botones y enlaces | `Enter` o `Espacio` |
| Abrir o cerrar filtros del listado | `Enter` sobre el `summary` |
| Limpiar el filtro de navegación | `Esc` con el filtro enfocado |
| Ir al contenido principal | `Tab` hasta el primer enlace de salto y `Enter` |
| Ajustar tamaño de texto | `Tab` hasta `A−` / `A+` y `Enter` |

El foco inicial de la página se mantiene en el orden natural del documento; los
enlaces de salto son los primeros elementos tabulables.

---

## 7. Verificación y pruebas

### 7.1 Comandos

```powershell
# Comprobaciones del proyecto
.\.venv\Scripts\python.exe manage.py check

# Pruebas de humo y accesibilidad del panel
.\.venv\Scripts\python.exe manage.py test api.tests_admin_accesibilidad -v 2

# Publicación de estáticos
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
```

### 7.2 Cobertura de las pruebas

`api/tests_admin_accesibilidad.py` verifica:

1. Login con `lang="es"`, enlace de salto, barra de accesibilidad, etiquetas de
   usuario y contraseña, y un solo `<h1>`.
2. Redirección de visitantes anónimos hacia el login.
3. Dashboard del superusuario con hero, barra de accesibilidad, accesos rápidos
   y módulos.
4. Listado con tabla descriptiva, `caption`, buscador etiquetado y `aria-sort`.
5. Insignias de estado con texto y clase CSS del tema accesible.
6. Formulario de alta con etiquetas asociadas a cada campo.
7. Declaración pública de accesibilidad sin sesión y con un solo `<h1>`.
8. Personal `is_staff` sin permisos recibe 403 en páginas de modelo (RBAC).
9. Insignias sin estilos inline (compatibles con temas y alto contraste).

### 7.3 Revisión manual recomendada

Antes de cada entrega se recomienda comprobar:

- Recorrido completo con `Tab` en login, dashboard, listado, formulario y
  confirmación de borrado.
- Zoom del navegador al 200 % y ancho de 320 px.
- Tema claro, tema oscuro, alto contraste y modo de colores forzados de Windows.
- Lector de pantalla (NVDA o VoiceOver) en el dashboard y en el formulario de
  alta.
- Activación de `prefers-reduced-motion` y del control manual de movimiento.
- Contraste con una herramienta de medición sobre los nuevos colores, si se
  modifican los tokens.

### 7.4 Resultados de Lighthouse

Se auditó el panel con Lighthouse de Chrome en cinco vistas y tres modos de
visualización, para un total de 15 combinaciones. Todas obtuvieron una
puntuación de accesibilidad de **1.0**, sin auditorías fallidas:

| Vista | Tema claro | Tema oscuro | Alto contraste |
| --- | --- | --- | --- |
| `/admin/login/` | 1.0 | 1.0 | 1.0 |
| `/admin/` (dashboard) | 1.0 | 1.0 | 1.0 |
| `/admin/accesibilidad/` | 1.0 | 1.0 | 1.0 |
| `/admin/api/herramienta/` (listado) | 1.0 | 1.0 | 1.0 |
| `/admin/api/herramienta/add/` (alta) | 1.0 | 1.0 | 1.0 |

La auditoría incluye contraste de color, enlaces de salto, nombres accesibles,
etiquetas de formulario, orden de encabezados, `aria-*`, tamaño de objetivos y
contenido en `forced-colors`, entre otras comprobaciones automáticas. La
revisión con lector de pantalla y teclado sigue siendo manual (sección 7.3).

---

## 8. Limitaciones conocidas

- Los widgets nativos de Django para fechas, horas y selección de relaciones
  dependen de JavaScript y del navegador. Mantienen etiquetas, errores y
  navegación por teclado, pero la experiencia puede variar entre lectores de
  pantalla.
- El panel de filtros del listado usa `<details>` nativo; en navegadores muy
  antiguos puede requerir un clic adicional para expandirse.
- La declaración de accesibilidad describe el panel, no los documentos PDF,
  imágenes o contenidos externos que se carguen mediante campos de archivo.
- El alto contraste manual y el modo de colores forzados del sistema son
  alternativas independientes; no se combinan entre sí.

---

## 9. Mantenimiento

1. **No eliminar los IDs nativos** (`#nav-sidebar`, `#toggle-nav-sidebar`,
   `#nav-filter`, `#result_list`, `#changelist-form`): los scripts de Django los
   necesitan.
2. **Mantener el orden de las hojas de estilo**: `buildcorp-admin.css` se carga
   después de los CSS de Django para prevalecer.
3. **Usar los tokens** `--bc-*` en lugar de colores literales. Si se agrega un
   color, verificar contraste en los tres temas.
4. **Separar texto y relleno**: para un control sólido con texto blanco usar
   `--bc-fill-*` y `--bc-on-fill`; los tokens de texto se aclaran en el tema
   oscuro y no sirven como fondo.
5. **Respetar la especificidad del tema claro**: los tokens claros se declaran
   en `:root, html[data-theme="light"]` para prevalecer sobre las variables de
   Django 6.1. No reducir ese selector a `:root`.
6. **Conservar las etiquetas y ayudas** al personalizar formularios: cada
   control debe tener `label`, y los errores deben quedar asociados con
   `aria-describedby`.
7. **Ejecutar las pruebas**, `manage.py check` y `collectstatic` antes de cada
   commit.
8. **Actualizar la declaración** (`accesibilidad.html`) cuando cambien los
   flujos, los atajos o las limitaciones.
9. **Revisar la matriz** al actualizar Django o al incorporar nuevos widgets.

---

## 10. Referencias

- W3C. *Web Content Accessibility Guidelines (WCAG) 2.2*. https://www.w3.org/TR/WCAG22/
- W3C. *Understanding WCAG 2.2*. https://www.w3.org/WAI/WCAG22/Understanding/
- W3C. *ARIA Authoring Practices Guide (APG)*. https://www.w3.org/WAI/ARIA/apg/
- Django Software Foundation. *Django admin documentation*. https://docs.djangoproject.com/en/6.1/ref/contrib/admin/
- MDN Web Docs. *Accessibility*. https://developer.mozilla.org/en-US/docs/Web/Accessibility

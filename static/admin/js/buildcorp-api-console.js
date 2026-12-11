/* ==========================================================================
   BUILDCORP · CONSOLA DE INTEGRACIÓN API (JSON + JWT)
   Consume /api/v1/ con fetch, obtiene tokens JWT y ejecuta CRUD de categorías.
   No usa innerHTML con datos de la API: todo se inserta con textContent para
   evitar inyección de HTML/JS desde la base de datos.
   ========================================================================== */
(function () {
    'use strict';

    var consoleRoot = document.getElementById('api-console');
    if (!consoleRoot) {
        return;
    }

    var API_BASE = consoleRoot.dataset.apiBase || '/api/v1';
    var ACCESS_KEY = 'buildcorp.jwt.access';
    var REFRESH_KEY = 'buildcorp.jwt.refresh';
    var USER_KEY = 'buildcorp.jwt.user';

    var authForm = document.getElementById('auth-form');
    var usernameInput = document.getElementById('api-username');
    var passwordInput = document.getElementById('api-password');
    var logoutBtn = document.getElementById('api-logout-btn');
    var tokenInfo = document.getElementById('api-token-info');
    var statusBox = document.getElementById('api-status');
    var statusText = document.getElementById('api-status-text');

    var crudSection = document.getElementById('api-crud-section');
    var toolsSection = document.getElementById('api-herramientas-section');

    var categoriaForm = document.getElementById('categoria-form');
    var categoriaId = document.getElementById('categoria-id');
    var categoriaNombre = document.getElementById('categoria-nombre');
    var categoriaDescripcion = document.getElementById('categoria-descripcion');
    var categoriaGuardar = document.getElementById('categoria-guardar');
    var categoriaLimpiar = document.getElementById('categoria-limpiar');
    var categoriaEliminar = document.getElementById('categoria-eliminar');
    var categoriaConfirmWrap = document.getElementById('categoria-confirm-wrap');
    var categoriaConfirmar = document.getElementById('categoria-confirmar');
    var categoriaRecargar = document.getElementById('categoria-recargar');
    var categoriaCount = document.getElementById('categoria-count');
    var categoriaTbody = document.getElementById('categoria-tbody');

    var herramientasRecargar = document.getElementById('herramientas-recargar');
    var herramientasCount = document.getElementById('herramientas-count');
    var herramientaTbody = document.getElementById('herramienta-tbody');

    var formatoCLP = new Intl.NumberFormat('es-CL', {
        style: 'currency',
        currency: 'CLP',
        maximumFractionDigits: 0
    });

    /* ---------------------------------------------------------------------
       Almacenamiento seguro (sessionStorage puede estar bloqueado)
       --------------------------------------------------------------------- */
    function guardar(clave, valor) {
        try {
            sessionStorage.setItem(clave, valor);
        } catch (error) {
            /* Sin almacenamiento: la sesión JWT vive solo en memoria. */
        }
    }

    function leer(clave) {
        try {
            return sessionStorage.getItem(clave);
        } catch (error) {
            return null;
        }
    }

    function borrar(clave) {
        try {
            sessionStorage.removeItem(clave);
        } catch (error) {
            /* Ignorar. */
        }
    }

    /* ---------------------------------------------------------------------
       Mensajes accesibles
       --------------------------------------------------------------------- */
    function mostrarEstado(mensaje, tono) {
        statusBox.hidden = false;
        statusBox.className = 'bc-callout';
        if (tono === 'warning') {
            statusBox.classList.add('bc-callout-warning');
        } else if (tono === 'danger') {
            statusBox.classList.add('bc-callout-danger');
        }
        statusText.textContent = mensaje;
    }

    function limpiarEstado() {
        statusBox.hidden = true;
        statusText.textContent = '';
    }

    /* ---------------------------------------------------------------------
       Utilidades JWT / HTTP
       --------------------------------------------------------------------- */
    function expiracionToken(token) {
        try {
            var base64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
            var bytes = Uint8Array.from(atob(base64), function (caracter) {
                return caracter.charCodeAt(0);
            });
            var payload = JSON.parse(new TextDecoder().decode(bytes));
            return payload.exp ? new Date(payload.exp * 1000) : null;
        } catch (error) {
            return null;
        }
    }

    function usuarioGuardado() {
        try {
            return JSON.parse(leer(USER_KEY) || '{}');
        } catch (error) {
            return {};
        }
    }

    function mostrarSesion(usuario) {
        var detalle = [];
        if (usuario.username) {
            detalle.push('usuario ' + usuario.username);
        }
        if (usuario.role) {
            detalle.push('rol ' + usuario.role);
        }
        var expira = expiracionToken(leer(ACCESS_KEY) || '');
        var texto = 'Sesión JWT activa';
        if (detalle.length) {
            texto += ' (' + detalle.join(' · ') + ')';
        }
        if (expira) {
            texto += '. Expira: ' + expira.toLocaleString('es-CL') + '.';
        }
        tokenInfo.textContent = texto;
        logoutBtn.hidden = false;
        crudSection.hidden = false;
        toolsSection.hidden = false;
        passwordInput.value = '';
    }

    function cerrarSesion(mensaje) {
        borrar(ACCESS_KEY);
        borrar(REFRESH_KEY);
        borrar(USER_KEY);
        tokenInfo.textContent = '';
        logoutBtn.hidden = true;
        crudSection.hidden = true;
        toolsSection.hidden = true;
        limpiarFormularioCategoria();
        if (mensaje) {
            mostrarEstado(mensaje, 'warning');
        }
    }

    function cabeceras(extra, conCuerpo) {
        var headers = new Headers(extra || {});
        headers.set('Accept', 'application/json');
        if (conCuerpo && !headers.has('Content-Type')) {
            headers.set('Content-Type', 'application/json');
        }
        var token = leer(ACCESS_KEY);
        if (token) {
            headers.set('Authorization', 'Bearer ' + token);
        }
        return headers;
    }

    async function refrescarToken() {
        var refresh = leer(REFRESH_KEY);
        if (!refresh) {
            return false;
        }
        try {
            var respuesta = await fetch(API_BASE + '/auth/token/refresh/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                body: JSON.stringify({ refresh: refresh }),
                credentials: 'same-origin'
            });
            if (!respuesta.ok) {
                return false;
            }
            var datos = await respuesta.json();
            if (!datos.access) {
                return false;
            }
            guardar(ACCESS_KEY, datos.access);
            return true;
        } catch (error) {
            return false;
        }
    }

    async function apiFetch(ruta, opciones, reintentar) {
        var config = opciones || {};
        var respuesta = await fetch(API_BASE + ruta, {
            method: config.method || 'GET',
            headers: cabeceras(config.headers, Boolean(config.body)),
            body: config.body,
            credentials: 'same-origin'
        });
        if (respuesta.status === 401 && reintentar !== false) {
            var renovado = await refrescarToken();
            if (renovado) {
                return apiFetch(ruta, opciones, false);
            }
            cerrarSesion('La sesión JWT expiró. Vuelve a ingresar tus credenciales.');
        }
        return respuesta;
    }

    async function mensajeDeError(respuesta) {
        var datos = null;
        try {
            datos = await respuesta.json();
        } catch (error) {
            datos = null;
        }
        if (!datos) {
            return 'HTTP ' + respuesta.status;
        }
        if (typeof datos === 'string') {
            return datos;
        }
        if (datos.detail) {
            return datos.detail;
        }
        var partes = [];
        Object.keys(datos).forEach(function (campo) {
            var valor = datos[campo];
            partes.push(campo + ': ' + (Array.isArray(valor) ? valor.join(' ') : String(valor)));
        });
        return partes.join(' · ') || ('HTTP ' + respuesta.status);
    }

    async function listaDeRespuesta(respuesta) {
        var datos = await respuesta.json();
        return Array.isArray(datos) ? datos : (datos.results || []);
    }

    /* ---------------------------------------------------------------------
       Render de tablas
       --------------------------------------------------------------------- */
    function filaVacia(columnas, mensaje) {
        var fila = document.createElement('tr');
        var celda = document.createElement('td');
        celda.colSpan = columnas;
        celda.className = 'bc-api-empty';
        celda.textContent = mensaje;
        fila.appendChild(celda);
        return fila;
    }

    function crearCelda(texto) {
        var celda = document.createElement('td');
        celda.textContent = texto === null || texto === undefined || texto === '' ? '—' : String(texto);
        return celda;
    }

    /* ---------------------------------------------------------------------
       CRUD de categorías
       --------------------------------------------------------------------- */
    async function cargarCategorias() {
        categoriaTbody.replaceChildren();
        var respuesta = await apiFetch('/categorias/');
        if (!respuesta.ok) {
            throw new Error(await mensajeDeError(respuesta));
        }
        var categorias = await listaDeRespuesta(respuesta);
        categoriaCount.textContent = categorias.length + ' categoría(s)';

        if (!categorias.length) {
            categoriaTbody.appendChild(filaVacia(5, 'No hay categorías registradas.'));
            return;
        }

        categorias.forEach(function (categoria) {
            var fila = document.createElement('tr');
            fila.appendChild(crearCelda(categoria.id));
            fila.appendChild(crearCelda(categoria.nombre));
            fila.appendChild(crearCelda(categoria.descripcion));
            fila.appendChild(crearCelda(categoria.total_herramientas));

            var acciones = document.createElement('td');
            var boton = document.createElement('button');
            boton.type = 'button';
            boton.className = 'bc-btn bc-btn-link bc-api-table-btn';
            boton.textContent = 'Editar';
            boton.setAttribute('aria-label', 'Editar categoría ' + categoria.nombre);
            boton.addEventListener('click', function () {
                seleccionarCategoria(categoria);
            });
            acciones.appendChild(boton);
            fila.appendChild(acciones);
            categoriaTbody.appendChild(fila);
        });
    }

    function seleccionarCategoria(categoria) {
        categoriaId.value = String(categoria.id);
        categoriaNombre.value = categoria.nombre || '';
        categoriaDescripcion.value = categoria.descripcion || '';
        categoriaGuardar.textContent = 'Actualizar categoría';
        categoriaEliminar.hidden = false;
        categoriaConfirmWrap.hidden = false;
        categoriaConfirmar.checked = false;
        categoriaNombre.focus();
        mostrarEstado('Categoría ' + categoria.id + ' cargada en el formulario.', 'info');
    }

    function limpiarFormularioCategoria() {
        categoriaForm.reset();
        categoriaId.value = '';
        categoriaGuardar.textContent = 'Crear categoría';
        categoriaEliminar.hidden = true;
        categoriaConfirmWrap.hidden = true;
        categoriaConfirmar.checked = false;
    }

    categoriaForm.addEventListener('submit', async function (evento) {
        evento.preventDefault();
        var id = categoriaId.value.trim();
        var nombre = categoriaNombre.value.trim();
        var descripcion = categoriaDescripcion.value.trim();

        if (!nombre) {
            mostrarEstado('El nombre de la categoría es obligatorio.', 'warning');
            categoriaNombre.focus();
            return;
        }

        categoriaGuardar.disabled = true;
        try {
            var respuesta = await apiFetch(id ? '/categorias/' + id + '/' : '/categorias/', {
                method: id ? 'PATCH' : 'POST',
                body: JSON.stringify({ nombre: nombre, descripcion: descripcion })
            });
            if (!respuesta.ok) {
                throw new Error(await mensajeDeError(respuesta));
            }
            mostrarEstado(
                id
                    ? 'Categoría ' + id + ' actualizada correctamente (HTTP ' + respuesta.status + ').'
                    : 'Categoría creada correctamente (HTTP ' + respuesta.status + ').',
                'success'
            );
            limpiarFormularioCategoria();
            await cargarCategorias();
        } catch (error) {
            mostrarEstado('No se pudo guardar la categoría: ' + error.message, 'danger');
        } finally {
            categoriaGuardar.disabled = false;
        }
    });

    categoriaEliminar.addEventListener('click', async function () {
        var id = categoriaId.value.trim();
        if (!id) {
            mostrarEstado('Selecciona una categoría del listado antes de eliminar.', 'warning');
            return;
        }
        if (!categoriaConfirmar.checked) {
            mostrarEstado('Marca la casilla de confirmación para eliminar la categoría.', 'warning');
            categoriaConfirmar.focus();
            return;
        }
        categoriaEliminar.disabled = true;
        try {
            var respuesta = await apiFetch('/categorias/' + id + '/', { method: 'DELETE' });
            if (!respuesta.ok) {
                throw new Error(await mensajeDeError(respuesta));
            }
            mostrarEstado('Categoría ' + id + ' eliminada correctamente (HTTP ' + respuesta.status + ').', 'success');
            limpiarFormularioCategoria();
            await cargarCategorias();
        } catch (error) {
            mostrarEstado('No se pudo eliminar la categoría: ' + error.message, 'danger');
        } finally {
            categoriaEliminar.disabled = false;
        }
    });

    categoriaLimpiar.addEventListener('click', function () {
        limpiarFormularioCategoria();
        limpiarEstado();
        categoriaNombre.focus();
    });

    categoriaRecargar.addEventListener('click', async function () {
        try {
            await cargarCategorias();
            mostrarEstado('Listado de categorías actualizado.', 'success');
        } catch (error) {
            mostrarEstado('No se pudo cargar el listado: ' + error.message, 'danger');
        }
    });

    /* ---------------------------------------------------------------------
       Lectura de herramientas
       --------------------------------------------------------------------- */
    async function cargarHerramientas() {
        herramientaTbody.replaceChildren();
        var respuesta = await apiFetch('/herramientas/');
        if (!respuesta.ok) {
            throw new Error(await mensajeDeError(respuesta));
        }
        var herramientas = await listaDeRespuesta(respuesta);
        herramientasCount.textContent = herramientas.length + ' herramienta(s)';

        if (!herramientas.length) {
            herramientaTbody.appendChild(filaVacia(5, 'No hay herramientas registradas.'));
            return;
        }

        herramientas.forEach(function (herramienta) {
            var fila = document.createElement('tr');
            fila.appendChild(crearCelda(herramienta.codigo_activo));
            fila.appendChild(crearCelda(herramienta.nombre));
            fila.appendChild(crearCelda(herramienta.categoria_nombre));
            fila.appendChild(crearCelda(herramienta.estado_display || herramienta.estado));
            fila.appendChild(crearCelda(formatoCLP.format(herramienta.precio_por_dia || 0)));
            herramientaTbody.appendChild(fila);
        });
    }

    herramientasRecargar.addEventListener('click', async function () {
        try {
            await cargarHerramientas();
            mostrarEstado('Listado de herramientas actualizado.', 'success');
        } catch (error) {
            mostrarEstado('No se pudo cargar el inventario: ' + error.message, 'danger');
        }
    });

    /* ---------------------------------------------------------------------
       Autenticación
       --------------------------------------------------------------------- */
    authForm.addEventListener('submit', async function (evento) {
        evento.preventDefault();
        limpiarEstado();
        var username = usernameInput.value.trim();
        var password = passwordInput.value;
        if (!username || !password) {
            mostrarEstado('Ingresa usuario y contraseña para obtener el token.', 'warning');
            return;
        }

        var boton = authForm.querySelector('button[type="submit"]');
        boton.disabled = true;
        try {
            var respuesta = await fetch(API_BASE + '/auth/token/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                body: JSON.stringify({ username: username, password: password }),
                credentials: 'same-origin'
            });
            if (!respuesta.ok) {
                throw new Error(await mensajeDeError(respuesta));
            }
            var datos = await respuesta.json();
            guardar(ACCESS_KEY, datos.access);
            guardar(REFRESH_KEY, datos.refresh);
            guardar(USER_KEY, JSON.stringify(datos.user || {}));
            mostrarSesion(datos.user || {});
            mostrarEstado('Token JWT obtenido. Ya puedes operar contra la API.', 'success');
            await Promise.all([cargarCategorias(), cargarHerramientas()]);
        } catch (error) {
            mostrarEstado('No se pudo autenticar: ' + error.message, 'danger');
            passwordInput.value = '';
        } finally {
            boton.disabled = false;
        }
    });

    logoutBtn.addEventListener('click', function () {
        cerrarSesion('Sesión JWT cerrada. Los tokens se eliminaron del navegador.');
        usernameInput.focus();
    });

    /* ---------------------------------------------------------------------
       Arranque: si ya existe un token, restaurar la sesión y cargar datos.
       --------------------------------------------------------------------- */
    (async function iniciar() {
        if (!leer(ACCESS_KEY)) {
            return;
        }
        mostrarSesion(usuarioGuardado());
        try {
            await Promise.all([cargarCategorias(), cargarHerramientas()]);
        } catch (error) {
            mostrarEstado('No se pudieron cargar los datos: ' + error.message, 'danger');
        }
    })();
})();

"""
PRUEBAS DE HUMO Y ACCESIBILIDAD DEL PANEL ADMINISTRATIVO (API/TESTS_ADMIN_ACCESIBILIDAD.PY)

Cubren los flujos principales del panel personalizado de BuildCorp:

1. Inicio de sesión accesible (etiquetas, enlace de salto, barra de accesibilidad).
2. Redirección de visitantes anónimos y dashboard del superusuario.
3. Listado de herramientas con tabla descriptiva y buscador etiquetado.
4. Formulario de alta con etiquetas asociadas a cada campo.
5. Declaración pública de accesibilidad (sin sesión y con un solo <h1>).
6. Control de permisos: personal sin permisos recibe 403 en páginas de modelo.
7. Insignias de estado con texto y clases del tema accesible.
"""

from django.contrib import admin
from django.test import TestCase
from django.urls import reverse

from .admin import HerramientaAdmin
from .models import CategoriaHerramienta, CustomUser, Herramienta


class PanelAdminAccesibilidadTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superusuario = CustomUser.objects.create_superuser(
            username="prueba_admin",
            email="prueba_admin@example.com",
            password="ClaveSegura-2026",
            role="ADMIN",
        )
        cls.staff_sin_permisos = CustomUser.objects.create_user(
            username="prueba_staff",
            email="prueba_staff@example.com",
            password="ClaveSegura-2026",
            is_staff=True,
            role="CONTRATISTA",
        )
        categoria = CategoriaHerramienta.objects.create(nombre="Herramientas eléctricas")
        cls.herramienta = Herramienta.objects.create(
            codigo_activo="HERR-001",
            nombre="Taladro percutor",
            categoria=categoria,
        )

    # ------------------------------------------------------------------
    # Inicio de sesión
    # ------------------------------------------------------------------
    def test_login_accesible(self):
        respuesta = self.client.get(reverse("admin:login"))
        html = respuesta.content.decode("utf-8")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'lang="es"')
        self.assertContains(respuesta, 'class="skip-link')
        self.assertContains(respuesta, 'id="bc-a11y-toolbar"')
        self.assertContains(respuesta, 'for="id_username"')
        self.assertContains(respuesta, 'for="id_password"')
        self.assertContains(respuesta, "Inicia sesión en el panel")
        self.assertContains(respuesta, "aria-live")
        self.assertEqual(html.count("<h1"), 1)

    # ------------------------------------------------------------------
    # Dashboard y control de acceso
    # ------------------------------------------------------------------
    def test_dashboard_anonimo_redirige_al_login(self):
        respuesta = self.client.get(reverse("admin:index"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("admin:login"), respuesta["Location"])

    def test_dashboard_del_superusuario(self):
        self.client.force_login(self.superusuario)
        respuesta = self.client.get(reverse("admin:index"))
        html = respuesta.content.decode("utf-8")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Centro de control de flota")
        self.assertContains(respuesta, "bc-a11y-toolbar")
        self.assertContains(respuesta, "Nueva herramienta")
        self.assertContains(respuesta, "Módulos de gestión")
        self.assertContains(respuesta, 'data-a11y-action="font-up"')
        self.assertEqual(html.count("<h1"), 1)

    # ------------------------------------------------------------------
    # Listados
    # ------------------------------------------------------------------
    def test_changelist_con_tabla_descriptiva_y_buscador(self):
        self.client.force_login(self.superusuario)
        respuesta = self.client.get(reverse("admin:api_herramienta_changelist"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'id="result_list"')
        self.assertContains(respuesta, "<caption")
        self.assertContains(respuesta, 'for="searchbar"')
        self.assertContains(respuesta, "HERR-001")
        # El ordenamiento por defecto (código de activo) informa aria-sort.
        self.assertContains(respuesta, "aria-sort=")

    def test_changelist_muestra_insignia_con_texto(self):
        self.client.force_login(self.superusuario)
        respuesta = self.client.get(reverse("admin:api_herramienta_changelist"))

        self.assertContains(respuesta, "bc-badge bc-badge-success")
        self.assertContains(respuesta, "DISPONIBLE")

    # ------------------------------------------------------------------
    # Formulario de alta
    # ------------------------------------------------------------------
    def test_formulario_de_alta_con_etiquetas_asociadas(self):
        self.client.force_login(self.superusuario)
        respuesta = self.client.get(reverse("admin:api_herramienta_add"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'for="id_codigo_activo"')
        self.assertContains(respuesta, 'for="id_nombre"')
        self.assertContains(respuesta, 'for="id_categoria"')
        self.assertContains(respuesta, 'for="id_estado"')
        self.assertContains(respuesta, 'for="id_precio_por_dia"')

    # ------------------------------------------------------------------
    # Declaración de accesibilidad
    # ------------------------------------------------------------------
    def test_declaracion_de_accesibilidad_es_publica(self):
        respuesta = self.client.get(reverse("admin_accesibilidad"))
        html = respuesta.content.decode("utf-8")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Declaración de accesibilidad")
        self.assertContains(respuesta, "WCAG 2.2")
        self.assertContains(respuesta, "Barra de accesibilidad")
        self.assertContains(respuesta, 'href="' + reverse("admin:login") + '"')
        self.assertEqual(html.count("<h1"), 1)

    # ------------------------------------------------------------------
    # Permisos (RBAC)
    # ------------------------------------------------------------------
    def test_staff_sin_permisos_recibe_403_en_paginas_de_modelo(self):
        self.client.force_login(self.staff_sin_permisos)
        respuesta = self.client.get(reverse("admin:api_herramienta_changelist"))
        self.assertEqual(respuesta.status_code, 403)

    # ------------------------------------------------------------------
    # Insignias y estilos del tema
    # ------------------------------------------------------------------
    def test_insignia_de_estado_usa_clase_y_texto(self):
        modelo_admin = HerramientaAdmin(Herramienta, admin.site)
        html = str(modelo_admin.estado_badge(self.herramienta))

        self.assertIn("bc-badge bc-badge-success", html)
        self.assertIn("DISPONIBLE", html)
        self.assertNotIn("background-color", html)

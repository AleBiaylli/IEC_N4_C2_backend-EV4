"""
VISTAS ADICIONALES DEL PANEL ADMINISTRATIVO (API/ADMIN_VIEWS.PY) - BUILDCORP

Contenido:
1. `accesibilidad_admin`: declaración de accesibilidad WCAG 2.2 AA del panel.
2. `api_consola_admin`: consola de integración frontend → API REST con JWT.

La declaración es pública para que cualquier persona pueda consultar el estado
de accesibilidad. La consola API requiere una cuenta de administración.
"""

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.template.response import TemplateResponse
from django.views.decorators.http import require_safe


@require_safe
def accesibilidad_admin(request):
    """Página institucional con la declaración de accesibilidad del panel."""
    contexto = admin.site.each_context(request)
    contexto.update(
        {
            "title": "Declaración de accesibilidad",
            "subtitle": "Compromiso WCAG 2.2 nivel AA",
            "es_pagina_accesibilidad": True,
        }
    )
    return TemplateResponse(request, "admin/accesibilidad.html", contexto)


@staff_member_required
def api_consola_admin(request):
    """Consola que consume la API JSON con autenticación JWT."""
    contexto = admin.site.each_context(request)
    contexto.update(
        {
            "title": "Consola de integración API",
            "subtitle": "Operaciones CRUD con JSON y JWT",
            "es_pagina_api_consola": True,
        }
    )
    return TemplateResponse(request, "admin/api_consola.html", contexto)


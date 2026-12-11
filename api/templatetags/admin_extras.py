"""
ETIQUETAS DE PLANTILLA PARA EL PANEL ADMINISTRATIVO (API/TEMPLATETAGS/ADMIN_EXTRAS.PY)
BuildCorp - Panel de administración accesible.

Contenido:
1. `admin_dashboard_metrics`: métricas en vivo para el dashboard del admin.
2. `icono_modelo`: icono (sprite SVG) según el modelo administrado.
3. `descripcion_modelo`: descripción breve y accesible de cada modelo.
4. `estado_alerta`: normaliza el nivel de una alerta para estilos y ARIA.
"""

from datetime import timedelta

from django import template
from django.db.models import Sum
from django.utils import timezone

register = template.Library()


@register.simple_tag
def admin_dashboard_metrics():
    """
    Calcula las métricas del dashboard de administración.

    Devuelve siempre un diccionario con las claves esperadas por la plantilla.
    Si la base de datos no está disponible, retorna ``disponible=False`` para
    que el dashboard muestre un aviso en lugar de romper la página.
    """
    datos = {
        "disponible": False,
        "total_herramientas": 0,
        "disponibles": 0,
        "en_uso": 0,
        "en_mantenimiento": 0,
        "porcentaje_disponible": 0,
        "total_alquileres": 0,
        "alquileres_activos": 0,
        "alquileres_atrasados": 0,
        "tarifa_diaria_comprometida": 0,
        "total_contratistas": 0,
        "contratistas_morosos": 0,
        "mantenimientos_proximos": 0,
        "total_usuarios_staff": 0,
        "alertas": [],
    }

    try:
        from api.models import (  # Import local para evitar ciclos en el arranque.
            Alquiler,
            Contratista,
            CustomUser,
            Herramienta,
            Mantenimiento,
        )

        ahora = timezone.now()
        hoy = timezone.localdate()
        limite_treinta_dias = hoy + timedelta(days=30)

        datos["total_herramientas"] = Herramienta.objects.count()
        datos["disponibles"] = Herramienta.objects.filter(estado="DISPONIBLE").count()
        datos["en_uso"] = Herramienta.objects.filter(estado="EN_USO").count()
        datos["en_mantenimiento"] = Herramienta.objects.filter(
            estado="MANTENIMIENTO"
        ).count()

        if datos["total_herramientas"]:
            datos["porcentaje_disponible"] = round(
                datos["disponibles"] * 100 / datos["total_herramientas"]
            )

        datos["total_alquileres"] = Alquiler.objects.count()
        datos["alquileres_activos"] = Alquiler.objects.filter(estado="ACTIVO").count()
        datos["alquileres_atrasados"] = (
            Alquiler.objects.filter(estado="ATRASADO").count()
            + Alquiler.objects.filter(
                estado="ACTIVO", fecha_devolucion_estimada__lt=ahora
            ).count()
        )

        tarifa = Alquiler.objects.filter(estado="ACTIVO").aggregate(
            total=Sum("herramienta__precio_por_dia")
        )
        datos["tarifa_diaria_comprometida"] = tarifa["total"] or 0

        datos["total_contratistas"] = Contratista.objects.count()
        datos["contratistas_morosos"] = Contratista.objects.filter(
            bloqueado_por_morosidad=True
        ).count()

        datos["mantenimientos_proximos"] = Mantenimiento.objects.filter(
            proximo_mantenimiento__gte=hoy,
            proximo_mantenimiento__lte=limite_treinta_dias,
        ).count()

        datos["total_usuarios_staff"] = CustomUser.objects.filter(
            is_staff=True, is_active=True
        ).count()

        if datos["alquileres_atrasados"]:
            datos["alertas"].append(
                {
                    "nivel": "peligro",
                    "texto": f"{datos['alquileres_atrasados']} alquiler(es) activo(s) con devolución vencida.",
                    "url_nombre": "admin:api_alquiler_changelist",
                }
            )
        if datos["contratistas_morosos"]:
            datos["alertas"].append(
                {
                    "nivel": "advertencia",
                    "texto": f"{datos['contratistas_morosos']} contratista(s) bloqueado(s) por morosidad.",
                    "url_nombre": "admin:api_contratista_changelist",
                }
            )
        if datos["mantenimientos_proximos"]:
            datos["alertas"].append(
                {
                    "nivel": "info",
                    "texto": f"{datos['mantenimientos_proximos']} mantenimiento(s) programado(s) en los próximos 30 días.",
                    "url_nombre": "admin:api_mantenimiento_changelist",
                }
            )

        datos["disponible"] = True
    except Exception:  # pragma: no cover - defensivo ante BD no disponible.
        return datos

    return datos


@register.filter
def icono_modelo(object_name):
    """Devuelve el identificador de un símbolo SVG según el modelo."""
    mapa = {
        "herramienta": "tool",
        "categoriaherramienta": "tag",
        "contratista": "building",
        "customuser": "users",
        "user": "users",
        "group": "shield",
        "alquiler": "contract",
        "mantenimiento": "wrench",
        "carroitem": "cart",
    }
    return mapa.get((object_name or "").lower(), "folder")


@register.filter
def descripcion_modelo(object_name):
    """Descripción breve y en lenguaje claro de cada modelo administrado."""
    mapa = {
        "herramienta": "Equipos de obra, tarifa diaria, horómetro y estado operativo.",
        "categoriaherramienta": "Clasificación técnica de la flota de equipos.",
        "contratista": "Empresas clientes, RUT y estado de morosidad.",
        "customuser": "Cuentas de acceso, roles RBAC y permisos del sistema.",
        "user": "Cuentas de acceso al panel de administración.",
        "group": "Agrupación de permisos para los usuarios del sistema.",
        "alquiler": "Contratos de arriendo, devoluciones y firmas digitales.",
        "mantenimiento": "Bitácora de intervenciones preventivas y correctivas.",
        "carroitem": "Solicitudes de alquiler guardadas por cada contratista.",
    }
    return mapa.get(
        (object_name or "").lower(),
        "Módulo de gestión del sistema BuildCorp.",
    )


@register.filter
def clp(valor):
    """Formatea un entero como monto en pesos chilenos."""
    try:
        return "${:,.0f} CLP".format(int(valor)).replace(",", ".")
    except (TypeError, ValueError):
        return "$0 CLP"

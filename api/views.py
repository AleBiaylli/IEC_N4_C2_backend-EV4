"""
VISTAS Y LÓGICA DE NEGOCIO (API/VIEWS.PY) - BUILDCORP

Contenido principal:
1. Permisos RBAC (IsAdminOrReadOnly, IsOwnerContratistaOrAdmin).
2. Endpoints API RESTful con ModelViewSet (Django REST Framework).
3. Vistas del Portal Web (Dashboard, Catálogo, Mis Solicitudes, Alquileres).
4. Módulo de Autenticación, Carro Persistente y Pasarela Webpay Plus.
"""

from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from django.db.models import ProtectedError
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import hashlib

from .models import (
    CustomUser, Contratista, CategoriaHerramienta, 
    Herramienta, Alquiler, Mantenimiento, CarroItem
)
from .serializers import (
    CustomUserSerializer, ContratistaSerializer, 
    CategoriaHerramientaSerializer, HerramientaSerializer, 
    AlquilerSerializer, MantenimientoSerializer, CarroItemSerializer,
    CustomTokenObtainPairSerializer
)

# ==============================================================================
# 1. PERMISOS PERSONALIZADOS DE SEGURIDAD (RBAC)
# ==============================================================================

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Permite lectura pública (GET, HEAD, OPTIONS) y restringe operaciones de escritura
    (POST, PUT, DELETE) exclusivamente a usuarios con rol ADMIN o superusuarios (is_staff).
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and (
            getattr(request.user, 'role', None) == 'ADMIN' or request.user.is_staff
        )


class IsOwnerContratistaOrAdmin(permissions.BasePermission):
    """
    Permite a los administradores ver todos los objetos, mientras que los contratistas
    solo pueden consultar u operar sobre sus propios registros de arriendo.
    """
    def has_object_permission(self, request, view, obj):
        if request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN':
            return True
        contratista_perfil = getattr(request.user, 'perfil_contratista', None)
        return contratista_perfil is not None and obj.contratista == contratista_perfil


# ==============================================================================
# 2. ENDPOINTS RESTFUL (DRF VIEWSETS - OPERACIONES CRUD COMPLETAS)
# ==============================================================================

class CategoriaHerramientaViewSet(viewsets.ModelViewSet):
    """
    API REST para la gestión CRUD de Categorías de Herramientas.
    """
    queryset = CategoriaHerramienta.objects.order_by('nombre')
    serializer_class = CategoriaHerramientaSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nombre', 'descripcion']
    ordering_fields = ['nombre']

    def destroy(self, request, *args, **kwargs):
        """Evita eliminar categorías con herramientas asociadas (PROTECT)."""
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "No se puede eliminar la categoría porque tiene "
                           "herramientas asociadas. Reasigna o elimina primero "
                           "esas herramientas."},
                status=status.HTTP_409_CONFLICT,
            )


class HerramientaViewSet(viewsets.ModelViewSet):
    """
    API REST para la gestión de Flota y Equipos.
    Incluye filtrado por disponibilidad/categoría y acciones personalizadas para mantenimiento.
    """
    queryset = Herramienta.objects.select_related('categoria').order_by('nombre')
    serializer_class = HerramientaSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'categoria']
    search_fields = ['codigo_activo', 'nombre', 'categoria__nombre']
    ordering_fields = ['nombre', 'horas_uso_acumuladas', 'codigo_activo']

    @action(detail=False, methods=['get'])
    def disponibles(self, request):
        """Endpoint personalizado: Devuelve únicamente las herramientas con estado DISPONIBLE."""
        disponibles = self.get_queryset().filter(estado='DISPONIBLE')
        serializer = self.get_serializer(disponibles, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAdminOrReadOnly])
    def enviar_a_mantenimiento(self, request, pk=None):
        """Endpoint personalizado: Modifica el estado del activo a MANTENIMIENTO y crea la bitácora."""
        with transaction.atomic():
            herramienta = Herramienta.objects.select_for_update().get(pk=pk)
            if herramienta.estado == 'EN_USO':
                return Response(
                    {"error": "No se puede enviar a mantenimiento una herramienta actualmente prestada."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            herramienta.estado = 'MANTENIMIENTO'
            herramienta.save()

            Mantenimiento.objects.create(
                herramienta=herramienta,
                tipo='PREVENTIVO',
                detalle=request.data.get('detalle', 'Mantenimiento preventivo programado'),
                proximo_mantenimiento=timezone.now().date() + timedelta(days=30)
            )

            return Response({
                "status": "Herramienta enviada a mantenimiento correctamente.",
                "herramienta": herramienta.codigo_activo
            })


class ContratistaViewSet(viewsets.ModelViewSet):
    """
    API REST para la administración de empresas Contratistas y gestión de desbloqueos por morosidad.
    """
    queryset = Contratista.objects.select_related('usuario').all()
    serializer_class = ContratistaSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['bloqueado_por_morosidad']
    search_fields = ['rut', 'razon_social', 'usuario__username']

    @action(detail=True, methods=['post'], permission_classes=[IsAdminOrReadOnly])
    def desbloquear(self, request, pk=None):
        """Endpoint exclusivo Admin: Restablece el acceso de un contratista bloqueado por morosidad."""
        contratista = self.get_object()
        contratista.bloqueado_por_morosidad = False
        contratista.save()
        return Response({"status": f"Contratista {contratista.razon_social} ha sido desbloqueado."})


class AlquilerViewSet(viewsets.ModelViewSet):
    """
    API REST para consultar y gestionar Contratos de Alquiler.
    Aplica filtrado por el rol del usuario (Contratista ve solo lo suyo, Admin ve todo).
    """
    queryset = Alquiler.objects.select_related('contratista', 'herramienta', 'herramienta__categoria').all()
    serializer_class = AlquilerSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerContratistaOrAdmin]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'contratista', 'herramienta']
    search_fields = ['responsable_obra', 'herramienta__nombre', 'contratista__razon_social']
    ordering_fields = ['fecha_prestamo', 'fecha_devolucion_estimada']

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or getattr(user, 'role', None) == 'ADMIN':
            return self.queryset
        contratista = getattr(user, 'perfil_contratista', None)
        if contratista:
            return self.queryset.filter(contratista=contratista)
        return Alquiler.objects.none()


class MantenimientoViewSet(viewsets.ModelViewSet):
    """
    API REST para el registro técnico de mantenimientos.
    """
    queryset = Mantenimiento.objects.select_related('herramienta').all()
    serializer_class = MantenimientoSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['tipo', 'herramienta']
    search_fields = ['herramienta__nombre', 'detalle']


# ==============================================================================
# 3. VISTAS DEL PORTAL WEB (HTML BOOTSTRAP)
# ==============================================================================

def landing_page_web(request):
    """Vista pública de bienvenida."""
    return render(request, 'landing.html')


@login_required(login_url='login_web')
def dashboard_principal(request):
    """
    Panel de Monitoreo de Flota. EXCLUSIVO PARA ROL ADMIN / STAFF.
    Calcula métricas clave en vivo: disponibilidad, equipos en uso y morosidad.
    """
    if not (request.user.is_staff or getattr(request.user, 'role', '') == 'ADMIN'):
        messages.error(request, "Acceso restringido: El panel de monitoreo es exclusivo para Administradores.")
        return redirect('catalogo_web')

    total_herramientas = Herramienta.objects.count()
    en_uso = Herramienta.objects.filter(estado='EN_USO').count()
    disponibles = Herramienta.objects.filter(estado='DISPONIBLE').count()
    en_mantenimiento = Herramienta.objects.filter(estado='MANTENIMIENTO').count()
    contratistas_bloqueados = Contratista.objects.filter(bloqueado_por_morosidad=True).count()

    context = {
        'total_herramientas': total_herramientas,
        'en_uso': en_uso,
        'disponibles': disponibles,
        'en_mantenimiento': en_mantenimiento,
        'contratistas_bloqueados': contratistas_bloqueados,
    }
    return render(request, 'dashboard.html', context)


def catalogo_herramientas_web(request):
    """
    Catálogo interactivo con cálculo dinámico de stock disponible y estado de mantenimiento.
    Permite filtrar por categoría y estado de disponibilidad.
    """
    categoria_id = request.GET.get('categoria')
    estado = request.GET.get('estado')

    herramientas = Herramienta.objects.select_related('categoria').all()

    if categoria_id:
        herramientas = herramientas.filter(categoria_id=categoria_id)
    if estado:
        herramientas = herramientas.filter(estado=estado)

    # Calcular stock en tiempo real por cada tipo de herramienta
    for h in herramientas:
        h.stock_disponible = Herramienta.objects.filter(
            nombre=h.nombre, 
            estado='DISPONIBLE'
        ).count()
        h.en_mantenimiento = (h.estado == 'MANTENIMIENTO')

    categorias = CategoriaHerramienta.objects.all()

    return render(request, 'catalogo.html', {
        'herramientas': herramientas,
        'categorias': categorias
    })


@login_required(login_url='login_web')
def lista_alquileres_web(request):
    """
    Panel Global de Alquileres & Control de Morosidad. EXCLUSIVO PARA ADMINISTRADORES.
    Verifica automáticamente contratos vencidos, los marca como ATRASADOS y bloquea al contratista.
    """
    user = request.user
    es_admin = user.is_staff or getattr(user, 'role', None) == 'ADMIN'

    if not es_admin:
        messages.warning(
            request, 
            "Acceso restringido: El panel global de alquileres y morosidad es exclusivo para Administradores."
        )
        return redirect('catalogo_web')

    ahora = timezone.now()
    # Identificar contratos con fecha de devolución superada
    alquileres_vencidos = Alquiler.objects.filter(estado='ACTIVO', fecha_devolucion_estimada__lt=ahora)

    # Actualizar estado de morosidad de forma atómica
    with transaction.atomic():
        for alquiler in alquileres_vencidos:
            alquiler.estado = 'ATRASADO'
            alquiler.save()
            alquiler.contratista.bloqueado_por_morosidad = True
            alquiler.contratista.save()

    alquileres = Alquiler.objects.select_related('contratista', 'herramienta').all().order_by('-fecha_prestamo')

    return render(request, 'alquileres.html', {
        'alquileres': alquileres,
        'es_admin': es_admin
    })


@login_required(login_url='login_web')
def mis_alquileres_web(request):
    """
    Vista personal del Contratista. Muestra únicamente sus propias solicitudes de arriendo.
    Redirige al Admin a la vista global de alquileres.
    """
    if request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN':
        messages.info(request, "Redirigido al panel global de alquileres de administración.")
        return redirect('alquileres_web')

    contratista = getattr(request.user, 'perfil_contratista', None)
    if not contratista:
        alquileres = Alquiler.objects.none()
    else:
        alquileres = Alquiler.objects.filter(contratista=contratista).select_related('herramienta').order_by('-fecha_prestamo')

    return render(request, 'mis_alquileres.html', {'alquileres': alquileres})


@login_required(login_url='login_web')
def devolver_alquiler_web(request, alquiler_id):
    """
    Procesa la devolución de una herramienta prestada.
    Marca el contrato como DEVUELTO, libera el activo a DISPONIBLE, actualiza el horómetro
    y desbloquea al contratista si no mantiene otras moras pendientes.
    """
    alquiler = get_object_or_404(Alquiler, id=alquiler_id)
    es_admin = request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN'
    contratista = getattr(request.user, 'perfil_contratista', None)

    if not es_admin and (not contratista or alquiler.contratista != contratista):
        messages.error(request, "No tiene permisos para modificar este contrato.")
        return redirect('mis_alquileres_web')

    if request.method == 'POST':
        with transaction.atomic():
            ahora = timezone.now()
            alquiler.fecha_devolucion_real = ahora
            alquiler.estado = 'DEVUELTO'
            alquiler.save()

            # Liberación del activo y cálculo de horas de uso
            herramienta = alquiler.herramienta
            herramienta.estado = 'DISPONIBLE'
            horas_usadas = int((ahora - alquiler.fecha_prestamo).total_seconds() // 3600)
            herramienta.horas_uso_acumuladas += max(horas_usadas, 1)
            herramienta.save()

            # Evaluación de morosidad pendiente
            moras_pendientes = Alquiler.objects.filter(contratista=alquiler.contratista, estado='ATRASADO').exists()
            if not moras_pendientes:
                alquiler.contratista.bloqueado_por_morosidad = False
                alquiler.contratista.save()

        messages.success(request, f"Devolución registrada exitosamente para '{alquiler.herramienta.nombre}'.")
        return redirect('alquileres_web' if es_admin else 'mis_alquileres_web')

    return render(request, 'confirmar_devolucion_cancelacion.html', {
        'alquiler': alquiler, 
        'accion': 'devolver'
    })


@login_required(login_url='login_web')
def cancelar_alquiler_web(request, alquiler_id):
    """
    Permite cancelar una solicitud activa y liberar inmediatamente la herramienta a la flota.
    """
    alquiler = get_object_or_404(Alquiler, id=alquiler_id)
    es_admin = request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN'
    contratista = getattr(request.user, 'perfil_contratista', None)

    if not es_admin and (not contratista or alquiler.contratista != contratista):
        messages.error(request, "No tiene permisos para cancelar esta solicitud.")
        return redirect('mis_alquileres_web')

    if request.method == 'POST':
        with transaction.atomic():
            herramienta = alquiler.herramienta
            herramienta.estado = 'DISPONIBLE'
            herramienta.save()

            alquiler.delete()

        messages.info(request, f"Solicitud para '{herramienta.nombre}' cancelada correctamente.")
        return redirect('alquileres_web' if es_admin else 'mis_alquileres_web')

    return render(request, 'confirmar_devolucion_cancelacion.html', {
        'alquiler': alquiler, 
        'accion': 'cancelar'
    })


# ==============================================================================
# 4. AUTENTICACIÓN, CARRO PERSISTENTE Y PASARELA WEBPAY PLUS
# ==============================================================================

def login_web_view(request):
    """
    Inicio de sesión unificado. Carga el carro guardado en BD a la sesión y redirige según el rol.
    """
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            # Cargar carro persistente guardado en la base de datos
            items_bd = list(CarroItem.objects.filter(usuario=user).values_list('herramienta_id', flat=True))
            request.session['carro_items'] = items_bd

            if user.is_staff or getattr(user, 'role', None) == 'ADMIN':
                messages.success(request, f"¡Sesión iniciada como Administrador ({user.username})!")
                return redirect('dashboard_admin')
            else:
                messages.success(request, f"¡Bienvenido, Contratista {user.username}!")
                return redirect('catalogo_web')
        else:
            messages.error(request, "Usuario o contraseña incorrectos. Verifique sus credenciales.")
    else:
        form = AuthenticationForm()

    return render(request, 'login.html', {'form': form})


def logout_web_view(request):
    """Cierra la sesión conservando el carro persistente en la BD."""
    logout(request)
    messages.info(request, "Has cerrado sesión correctamente. Tu carro se mantendrá guardado.")
    return redirect('home')


def registro_web_view(request):
    """Registro público para nuevos usuarios contratistas."""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'CONTRATISTA'
            user.save()
            login(request, user)
            messages.success(request, "Cuenta de Contratista creada exitosamente.")
            return redirect('catalogo_web')
    else:
        form = UserCreationForm()
    return render(request, 'registro.html', {'form': form})


def agregar_al_carro_html(request, herramienta_id):
    """
    Registra una herramienta en el carro persistente (BD CarroItem) y en la sesión activa.
    Permite el guardado tanto para Contratistas como para Administradores en pruebas.
    """
    if not request.user.is_authenticated:
        messages.warning(
            request, 
            "Para solicitar herramientas y generar un contrato de obra debe iniciar sesión como Contratista."
        )
        return redirect('login_web')

    herramienta = get_object_or_404(Herramienta, id=herramienta_id)

    # Persistir en la tabla CarroItem de la base de datos
    CarroItem.objects.get_or_create(usuario=request.user, herramienta=herramienta)

    # Actualizar la sesión
    carro = request.session.get('carro_items', [])
    if herramienta_id not in carro:
        carro.append(herramienta_id)
        request.session['carro_items'] = carro
        messages.success(request, f"'{herramienta.nombre}' añadida a la solicitud de contrato.")

    return redirect('mi_carro')


@login_required(login_url='login_web')
def mi_carro_view(request):
    """
    Muestra los activos agregados al carro.
    Sincroniza la base de datos con la sesión y envía la variable 'es_admin' al contexto HTML.
    Precarga la relación 'categoria' para evitar errores VariableDoesNotExist al renderizar.
    """
    es_admin = request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN'

    items_bd = list(CarroItem.objects.filter(usuario=request.user).values_list('herramienta_id', flat=True))
    carro_session = request.session.get('carro_items', [])
    carro_ids = list(set(items_bd + carro_session))
    request.session['carro_items'] = carro_ids

    # Se incluye select_related('categoria') para precargar la categoría en la consulta SQL
    items = Herramienta.objects.filter(id__in=carro_ids).select_related('categoria')

    return render(request, 'mi_carro.html', {
        'items': items,
        'es_admin': es_admin
    })


@login_required(login_url='login_web')
def eliminar_item_carro_view(request, item_id):
    """Elimina un activo del carrito tanto en la BD como en la sesión."""
    CarroItem.objects.filter(usuario=request.user, herramienta_id=item_id).delete()

    carro = request.session.get('carro_items', [])
    if item_id in carro:
        carro.remove(item_id)
        request.session['carro_items'] = carro
        messages.info(request, "Herramienta eliminada de la solicitud.")

    return redirect('mi_carro')


@login_required(login_url='login_web')
def editar_item_carro_view(request, item_id):
    return redirect('mi_carro')


@login_required(login_url='login_web')
def pago_web_view(request):
    """
    Paso 2 del Checkout: Muestra el resumen del contrato, valida morosidad
    y calcula la tarifa dinámica (precio_diario * cantidad * dias).
    Bloquea a los administradores para prevenir transacciones reales en Webpay.
    """
    es_admin = request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN'

    # Bloqueo explícito de pasarela de pago para administradores
    if request.method == 'POST' and es_admin:
        messages.warning(
            request, 
            "Modo Administrador: No es posible generar contratos ni procesar pagos reales en Webpay desde una cuenta de administración."
        )
        return redirect('mi_carro')

    contratista = getattr(request.user, 'perfil_contratista', None)
    if contratista and contratista.bloqueado_por_morosidad:
        messages.error(
            request, 
            "SOLICITUD RECHAZADA: Su empresa registra devoluciones atrasadas y morosidad activa."
        )
        return redirect('mi_carro')

    items_bd = list(CarroItem.objects.filter(usuario=request.user).values_list('herramienta_id', flat=True))
    carro_session = request.session.get('carro_items', [])
    carro_ids = list(set(items_bd + carro_session))
    request.session['carro_items'] = carro_ids

    items = Herramienta.objects.filter(id__in=carro_ids).select_related('categoria')

    if not items.exists():
        messages.error(request, "El carro de solicitudes está vacío.")
        return redirect('catalogo_web')

    herramienta_base = items.first()
    stock_disponible = Herramienta.objects.filter(
        nombre=herramienta_base.nombre, 
        estado='DISPONIBLE'
    ).count()

    # Si el usuario confirma la firma (envío POST), calcular tarifa y pasar a Webpay
    if request.method == 'POST':
        cantidad = int(request.POST.get('cantidad', 1))
        dias = int(request.POST.get('dias_estimados', 7))
        precio_diario = herramienta_base.precio_por_dia
        
        monto_total = cantidad * dias * precio_diario

        context_webpay = {
            'cantidad': cantidad,
            'responsable_obra': request.POST.get('responsable_obra', request.user.username),
            'dias_estimados': dias,
            'firma_digital': request.POST.get('firma_digital', f'FIRMA-DIGITAL-{request.user.id}-2026'),
            'monto_total': monto_total,
            'precio_diario': precio_diario,
            'herramienta_nombre': herramienta_base.nombre
        }
        return render(request, 'webpay_portal.html', context_webpay)

    return render(request, 'pago.html', {
        'items': items,
        'stock_disponible': stock_disponible,
        'es_admin': es_admin
    })


@login_required(login_url='login_web')
@transaction.atomic
def procesar_checkout_html(request):
    """
    Recepción y procesamiento de la transacción desde Webpay Plus.
    Asigna atómicamente las N unidades disponibles a estado EN_USO, genera los contratos y vacía el carro.
    """
    if request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN':
        messages.warning(request, "Operación denegada: Las cuentas de administración no ejecutan contratos de arriendo.")
        return redirect('mi_carro')

    if request.method == 'POST':
        items_bd = list(CarroItem.objects.filter(usuario=request.user).values_list('herramienta_id', flat=True))
        carro_session = request.session.get('carro_items', [])
        carro = list(set(items_bd + carro_session))

        if not carro:
            messages.error(request, "El carro de solicitudes está vacío.")
            return redirect('mi_carro')

        contratista, _ = Contratista.objects.get_or_create(
            usuario=request.user,
            defaults={
                'rut': '76.123.456-7',
                'razon_social': f'Empresa {request.user.username}',
                'telefono': '+56912345678'
            }
        )

        if contratista.bloqueado_por_morosidad:
            messages.error(request, "Operación bloqueada por morosidad activa.")
            return redirect('mi_carro')

        responsable = request.POST.get('responsable_obra', request.user.username)
        firma = request.POST.get('firma_digital', 'FIRMA-DIGITAL-001')
        dias = int(request.POST.get('dias_estimados', 7))
        cantidad_solicitada = int(request.POST.get('cantidad', 1))

        herramienta_base = get_object_or_404(Herramienta, id=carro[0])

        # Selección segura con bloqueo de filas para prevenir colisiones de stock
        disponibles = Herramienta.objects.select_for_update().filter(
            nombre=herramienta_base.nombre,
            estado='DISPONIBLE'
        )

        if disponibles.count() < cantidad_solicitada:
            messages.error(
                request, 
                f"No hay suficiente stock. Solicitó {cantidad_solicitada} unidades, pero solo hay {disponibles.count()} disponibles."
            )
            return redirect('pago_web')

        unidades_asignadas = disponibles[:cantidad_solicitada]
        alquileres_creados = []

        # Crear contrato individual por cada activo físico entregado
        for herramienta in unidades_asignadas:
            herramienta.estado = 'EN_USO'
            herramienta.save()

            alquiler = Alquiler.objects.create(
                contratista=contratista,
                herramienta=herramienta,
                fecha_devolucion_estimada=timezone.now() + timedelta(days=dias),
                responsable_obra=responsable,
                firma_digital=firma,
                estado='ACTIVO'
            )
            alquileres_creados.append(alquiler)

        # Limpiar carro persistente y de sesión al concretar la transacción exitosamente
        CarroItem.objects.filter(usuario=request.user).delete()
        request.session['carro_items'] = []

        messages.success(request, f"¡Pago Webpay Exitoso! Se generaron {len(alquileres_creados)} contratos de arriendo.")
        return redirect('confirmacion_compra', alquiler_id=alquileres_creados[0].id)

    return redirect('mi_carro')


@login_required(login_url='login_web')
def confirmacion_compra_view(request, alquiler_id):
    """Paso 3 del Checkout: Muestra la confirmación final del contrato emitiendo el ticket de entrega."""
    alquiler = get_object_or_404(Alquiler, id=alquiler_id)
    return render(request, 'confirmacion.html', {'alquiler': alquiler})


def pagina_no_encontrada_view(request, exception=None):
    """Vista personalizada para la captura de rutas no encontradas (Error HTTP 404)."""
    return render(request, '404.html', status=404)


# ==============================================================================
# 5. CLASES REST API COMPLEMENTARIAS (FLUJO DEL CONTRATISTA)
# ==============================================================================

class StockInsuficienteError(Exception):
    """Error de negocio cuando no hay unidades disponibles para el checkout."""

    def __init__(self, nombre, solicitadas, disponibles):
        self.nombre = nombre
        self.solicitadas = solicitadas
        self.disponibles = disponibles
        super().__init__(
            f"Stock insuficiente para '{nombre}': se solicitaron "
            f"{solicitadas} unidad(es) y hay {disponibles} disponible(s)."
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    """Entrega access/refresh + rol del usuario para el frontend."""

    serializer_class = CustomTokenObtainPairSerializer


class CarroHerramientasView(APIView):
    """
    Carro persistente del usuario autenticado.

    GET    /api/v1/carro/                 Lista los ítems guardados.
    POST   /api/v1/carro/                 Agrega o actualiza un ítem.
    DELETE /api/v1/carro/?herramienta=ID  Quita un ítem del carro.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = (
            CarroItem.objects.filter(usuario=request.user)
            .select_related('herramienta', 'herramienta__categoria')
            .order_by('id')
        )
        serializer = CarroItemSerializer(items, many=True)
        return Response({"count": items.count(), "results": serializer.data})

    def post(self, request):
        serializer = CarroItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        herramienta = serializer.validated_data['herramienta']
        cantidad = serializer.validated_data.get('cantidad', 1)

        item, creado = CarroItem.objects.update_or_create(
            usuario=request.user,
            herramienta=herramienta,
            defaults={'cantidad': cantidad},
        )
        salida = CarroItemSerializer(item)
        return Response(
            salida.data,
            status=status.HTTP_201_CREATED if creado else status.HTTP_200_OK,
        )

    def delete(self, request):
        herramienta_id = (
            request.query_params.get('herramienta')
            or request.data.get('herramienta')
        )
        if not herramienta_id:
            return Response(
                {"detail": "Indica la herramienta con ?herramienta=<id>."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        eliminados, _ = CarroItem.objects.filter(
            usuario=request.user, herramienta_id=herramienta_id
        ).delete()
        if not eliminados:
            return Response(
                {"detail": "El ítem no existe en el carro del usuario."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class CheckoutAlquilerView(APIView):
    """
    Procesa el carro del contratista y genera los contratos de alquiler.

    POST /api/v1/checkout/
    Body JSON: {"responsable_obra": "...", "dias_estimados": 7,
                "firma_digital": "opcional"}
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.is_staff or getattr(user, 'role', None) == 'ADMIN':
            return Response(
                {"detail": "Las cuentas de administración no generan contratos "
                           "de arriendo desde el checkout."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            dias = int(request.data.get('dias_estimados', 7))
        except (TypeError, ValueError):
            return Response(
                {"dias_estimados": ["Debe ser un número entero."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not 1 <= dias <= 365:
            return Response(
                {"dias_estimados": ["Debe estar entre 1 y 365 días."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        responsable = (request.data.get('responsable_obra') or '').strip()
        if not responsable:
            return Response(
                {"responsable_obra": ["Este campo es obligatorio."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        firma = (request.data.get('firma_digital') or '').strip()
        if not firma:
            # Firma determinista por usuario y momento; nunca queda vacía.
            firma = hashlib.sha256(
                f"{user.pk}:{timezone.now().isoformat()}".encode('utf-8')
            ).hexdigest()

        items = list(
            CarroItem.objects.filter(usuario=user)
            .select_related('herramienta')
            .order_by('id')
        )
        if not items:
            return Response(
                {"detail": "El carro de solicitudes está vacío."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        contratista, _ = Contratista.objects.get_or_create(
            usuario=user,
            defaults={
                'rut': f'PEND-{user.pk}',
                'razon_social': f'Empresa {user.username}',
                'telefono': '+56900000000',
            },
        )
        if contratista.bloqueado_por_morosidad:
            return Response(
                {"detail": "Operación bloqueada por morosidad activa."},
                status=status.HTTP_403_FORBIDDEN,
            )

        creados = []
        total_estimado = 0
        try:
            with transaction.atomic():
                for item in items:
                    unidades = list(
                        Herramienta.objects.select_for_update()
                        .filter(
                            nombre=item.herramienta.nombre,
                            estado='DISPONIBLE',
                        )
                        .order_by('id')[:item.cantidad]
                    )
                    if len(unidades) < item.cantidad:
                        raise StockInsuficienteError(
                            item.herramienta.nombre,
                            item.cantidad,
                            len(unidades),
                        )

                    for herramienta in unidades:
                        herramienta.estado = 'EN_USO'
                        herramienta.save(update_fields=['estado'])

                        alquiler = Alquiler.objects.create(
                            contratista=contratista,
                            herramienta=herramienta,
                            fecha_devolucion_estimada=(
                                timezone.now() + timedelta(days=dias)
                            ),
                            responsable_obra=responsable,
                            firma_digital=firma,
                            estado='ACTIVO',
                        )
                        creados.append(alquiler)
                        total_estimado += herramienta.precio_por_dia * dias

                CarroItem.objects.filter(usuario=user).delete()
        except StockInsuficienteError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            {
                "status": f"Checkout exitoso: {len(creados)} contrato(s) creado(s).",
                "total_estimado_clp": total_estimado,
                "alquileres": AlquilerSerializer(creados, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )


class MisAlquileresView(APIView):
    """
    Listado de alquileres del usuario autenticado.

    GET /api/v1/mis-alquileres/?estado=ACTIVO
    El administrador ve todos los contratos; el contratista solo los propios.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        es_admin = user.is_staff or getattr(user, 'role', None) == 'ADMIN'

        qs = Alquiler.objects.select_related(
            'contratista', 'herramienta', 'herramienta__categoria'
        )
        if not es_admin:
            contratista = getattr(user, 'perfil_contratista', None)
            qs = qs.filter(contratista=contratista) if contratista else qs.none()

        estado = request.query_params.get('estado')
        if estado:
            qs = qs.filter(estado=estado)

        qs = qs.order_by('-fecha_prestamo')
        return Response({
            "count": qs.count(),
            "results": AlquilerSerializer(qs, many=True).data,
        })


class CambiarEstadoAlquilerView(APIView):
    """
    Cambia el estado de un alquiler.

    PATCH /api/v1/alquileres/<id>/estado/  Body: {"estado": "DEVUELTO"}
    - Administrador: ACTIVO, DEVUELTO o ATRASADO.
    - Contratista: solo DEVUELTO y únicamente sobre sus propios contratos.
    """

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk=None):
        alquiler = get_object_or_404(
            Alquiler.objects.select_related('herramienta', 'contratista'),
            pk=pk,
        )
        user = request.user
        es_admin = user.is_staff or getattr(user, 'role', None) == 'ADMIN'
        contratista = getattr(user, 'perfil_contratista', None)

        if not es_admin and (
            not contratista or alquiler.contratista_id != contratista.id
        ):
            return Response(
                {"detail": "No tiene permisos sobre este contrato."},
                status=status.HTTP_403_FORBIDDEN,
            )

        nuevo_estado = request.data.get('estado')
        estados_validos = dict(Alquiler.ESTADO_ALQUILER)
        if nuevo_estado not in estados_validos:
            return Response(
                {"estado": [
                    "Valores válidos: " + ", ".join(estados_validos.keys())
                ]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not es_admin and nuevo_estado != 'DEVUELTO':
            return Response(
                {"detail": "El contratista solo puede registrar la devolución "
                           "de sus alquileres."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if nuevo_estado == 'DEVUELTO' and alquiler.estado == 'DEVUELTO':
            return Response(
                {"detail": "El alquiler ya se encuentra devuelto."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            if nuevo_estado == 'DEVUELTO':
                ahora = timezone.now()
                alquiler.fecha_devolucion_real = ahora
                alquiler.estado = 'DEVUELTO'
                alquiler.save(update_fields=['fecha_devolucion_real', 'estado'])

                herramienta = alquiler.herramienta
                herramienta.estado = 'DISPONIBLE'
                horas_usadas = int(
                    (ahora - alquiler.fecha_prestamo).total_seconds() // 3600
                )
                herramienta.horas_uso_acumuladas += max(horas_usadas, 1)
                herramienta.save(
                    update_fields=['estado', 'horas_uso_acumuladas']
                )

                moras_pendientes = (
                    Alquiler.objects.filter(
                        contratista=alquiler.contratista,
                        estado='ATRASADO',
                    )
                    .exclude(pk=alquiler.pk)
                    .exists()
                )
                if not moras_pendientes:
                    alquiler.contratista.bloqueado_por_morosidad = False
                    alquiler.contratista.save(
                        update_fields=['bloqueado_por_morosidad']
                    )
            elif nuevo_estado == 'ATRASADO':
                alquiler.estado = 'ATRASADO'
                alquiler.save(update_fields=['estado'])
                alquiler.contratista.bloqueado_por_morosidad = True
                alquiler.contratista.save(
                    update_fields=['bloqueado_por_morosidad']
                )
            else:  # ACTIVO
                alquiler.estado = 'ACTIVO'
                alquiler.fecha_devolucion_real = None
                alquiler.save(
                    update_fields=['estado', 'fecha_devolucion_real']
                )
                herramienta = alquiler.herramienta
                herramienta.estado = 'EN_USO'
                herramienta.save(update_fields=['estado'])

        return Response(AlquilerSerializer(alquiler).data)

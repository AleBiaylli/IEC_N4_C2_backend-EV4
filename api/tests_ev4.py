"""
Pruebas de integración EV4: JWT, CRUD JSON, carro y checkout.

Se ejecutan con SQLite para no depender de PostgreSQL local:
    DB_ENGINE=django.db.backends.sqlite3 python manage.py test api.tests_ev4
"""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    Alquiler,
    CarroItem,
    CategoriaHerramienta,
    Contratista,
    CustomUser,
    Herramienta,
)


class EV4APITestCase(APITestCase):
    """Cubre el flujo frontend/API JWT exigido por la evaluación."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = CustomUser.objects.create_user(
            username='admin_ev4',
            password='ClaveSegura123',
            role='ADMIN',
            is_staff=True,
        )
        cls.contratista_user = CustomUser.objects.create_user(
            username='contratista_ev4',
            password='ClaveSegura123',
            role='CONTRATISTA',
        )
        cls.contratista = Contratista.objects.create(
            usuario=cls.contratista_user,
            rut='76.111.222-3',
            razon_social='Constructora EV4 SpA',
            telefono='+56911112222',
        )
        cls.categoria = CategoriaHerramienta.objects.create(
            nombre='Herramientas eléctricas',
            descripcion='Taladros, esmeriles y sierras.',
        )
        cls.herramienta = Herramienta.objects.create(
            codigo_activo='EV4-001',
            nombre='Taladro percutor',
            categoria=cls.categoria,
            estado='DISPONIBLE',
            precio_por_dia=12000,
        )

    def autenticar(self, username, password='ClaveSegura123'):
        respuesta = self.client.post(
            reverse('token_obtain_pair'),
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertIn('access', respuesta.data)
        self.assertIn('refresh', respuesta.data)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {respuesta.data['access']}"
        )
        return respuesta.data

    # ------------------------------------------------------------------
    # JWT y autorización
    # ------------------------------------------------------------------
    def test_token_incluye_rol_del_usuario(self):
        datos = self.autenticar('admin_ev4')
        self.assertEqual(datos['user']['role'], 'ADMIN')
        self.assertTrue(datos['user']['is_staff'])

    def test_anonimo_puede_leer_pero_no_escribir(self):
        listado = self.client.get(reverse('categoria-list'))
        self.assertEqual(listado.status_code, status.HTTP_200_OK)

        creacion = self.client.post(
            reverse('categoria-list'),
            {'nombre': 'Categoría anónima'},
            format='json',
        )
        self.assertIn(
            creacion.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    # ------------------------------------------------------------------
    # CRUD JSON con JWT
    # ------------------------------------------------------------------
    def test_admin_crea_actualiza_y_elimina_categoria(self):
        self.autenticar('admin_ev4')

        crear = self.client.post(
            reverse('categoria-list'),
            {'nombre': 'Andamios', 'descripcion': 'Estructuras temporales.'},
            format='json',
        )
        self.assertEqual(crear.status_code, status.HTTP_201_CREATED)
        categoria_id = crear.data['id']
        self.assertEqual(crear.data['nombre'], 'Andamios')

        actualizar = self.client.patch(
            reverse('categoria-detail', args=[categoria_id]),
            {'descripcion': 'Andamios y plataformas.'},
            format='json',
        )
        self.assertEqual(actualizar.status_code, status.HTTP_200_OK)
        self.assertEqual(
            actualizar.data['descripcion'], 'Andamios y plataformas.'
        )

        eliminar = self.client.delete(
            reverse('categoria-detail', args=[categoria_id])
        )
        self.assertEqual(eliminar.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            CategoriaHerramienta.objects.filter(pk=categoria_id).exists()
        )

    def test_no_elimina_categoria_con_herramientas(self):
        self.autenticar('admin_ev4')
        respuesta = self.client.delete(
            reverse('categoria-detail', args=[self.categoria.pk])
        )
        self.assertEqual(respuesta.status_code, status.HTTP_409_CONFLICT)

    def test_contratista_no_puede_crear_categoria(self):
        self.autenticar('contratista_ev4')
        respuesta = self.client.post(
            reverse('categoria-list'),
            {'nombre': 'Categoría no autorizada'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # Carro y checkout
    # ------------------------------------------------------------------
    def test_carro_y_checkout_generan_contratos(self):
        self.autenticar('contratista_ev4')

        agregar = self.client.post(
            reverse('api_carro'),
            {'herramienta': self.herramienta.pk, 'cantidad': 1},
            format='json',
        )
        self.assertEqual(agregar.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CarroItem.objects.count(), 1)

        listado = self.client.get(reverse('api_carro'))
        self.assertEqual(listado.status_code, status.HTTP_200_OK)
        self.assertEqual(listado.data['count'], 1)

        checkout = self.client.post(
            reverse('api_checkout'),
            {
                'responsable_obra': 'Jefa de obra EV4',
                'dias_estimados': 5,
            },
            format='json',
        )
        self.assertEqual(checkout.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(checkout.data['alquileres']), 1)
        self.assertEqual(checkout.data['total_estimado_clp'], 12000 * 5)

        self.herramienta.refresh_from_db()
        self.assertEqual(self.herramienta.estado, 'EN_USO')
        self.assertEqual(CarroItem.objects.count(), 0)
        self.assertEqual(
            Alquiler.objects.filter(contratista=self.contratista).count(), 1
        )

    def test_checkout_sin_stock_devuelve_409(self):
        self.autenticar('contratista_ev4')
        self.client.post(
            reverse('api_carro'),
            {'herramienta': self.herramienta.pk, 'cantidad': 2},
            format='json',
        )
        respuesta = self.client.post(
            reverse('api_checkout'),
            {'responsable_obra': 'Jefe de obra', 'dias_estimados': 3},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Alquiler.objects.count(), 0)

    def test_admin_no_puede_usar_checkout(self):
        self.autenticar('admin_ev4')
        respuesta = self.client.post(
            reverse('api_checkout'),
            {'responsable_obra': 'Admin', 'dias_estimados': 3},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # Mis alquileres y cambio de estado
    # ------------------------------------------------------------------
    def test_contratista_ve_sus_alquileres_y_registra_devolucion(self):
        self.autenticar('contratista_ev4')
        alquiler = Alquiler.objects.create(
            contratista=self.contratista,
            herramienta=self.herramienta,
            fecha_devolucion_estimada=timezone.now() + timedelta(days=3),
            responsable_obra='Jefe de obra',
            firma_digital='firma-de-prueba',
            estado='ACTIVO',
        )
        self.herramienta.estado = 'EN_USO'
        self.herramienta.save(update_fields=['estado'])

        listado = self.client.get(reverse('api_mis_alquileres'))
        self.assertEqual(listado.status_code, status.HTTP_200_OK)
        self.assertEqual(listado.data['count'], 1)

        devolucion = self.client.patch(
            reverse('api_cambiar_estado', args=[alquiler.pk]),
            {'estado': 'DEVUELTO'},
            format='json',
        )
        self.assertEqual(devolucion.status_code, status.HTTP_200_OK)
        self.assertEqual(devolucion.data['estado'], 'DEVUELTO')

        alquiler.refresh_from_db()
        self.herramienta.refresh_from_db()
        self.assertEqual(alquiler.estado, 'DEVUELTO')
        self.assertEqual(self.herramienta.estado, 'DISPONIBLE')

    def test_contratista_no_puede_marcar_atraso(self):
        self.autenticar('contratista_ev4')
        alquiler = Alquiler.objects.create(
            contratista=self.contratista,
            herramienta=self.herramienta,
            fecha_devolucion_estimada=timezone.now() + timedelta(days=3),
            responsable_obra='Jefe de obra',
            firma_digital='firma-de-prueba',
            estado='ACTIVO',
        )
        respuesta = self.client.patch(
            reverse('api_cambiar_estado', args=[alquiler.pk]),
            {'estado': 'ATRASADO'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # Consola frontend
    # ------------------------------------------------------------------
    def test_consola_api_solo_para_staff(self):
        respuesta = self.client.get('/admin/api-consola/')
        self.assertEqual(respuesta.status_code, status.HTTP_302_FOUND)

        self.client.force_login(self.admin)
        respuesta = self.client.get('/admin/api-consola/')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertContains(respuesta, 'Consola de integración API')

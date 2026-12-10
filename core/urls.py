from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .api_views import LibroViewSet, CategoriaViewSet, AutorViewSet, PrestamoViewSet

router = DefaultRouter()
router.register(r'libros', LibroViewSet, basename='api-libros')
router.register(r'categorias', CategoriaViewSet, basename='api-categorias')
router.register(r'autores', AutorViewSet, basename='api-autores')
router.register(r'prestamos', PrestamoViewSet, basename='api-prestamos')

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/', views.registro_view, name='registro'),

    # Dashboard & Perfil
    path('', views.dashboard, name='dashboard'),
    path('perfil/', views.perfil_view, name='perfil'),
    path('perfil/password/', views.cambiar_password, name='cambiar_password'),

    # Categorías
    path('categorias/', views.categoria_list, name='categoria_list'),
    path('categorias/nueva/', views.categoria_create, name='categoria_create'),
    path('categorias/<int:pk>/editar/', views.categoria_edit, name='categoria_edit'),
    path('categorias/<int:pk>/eliminar/', views.categoria_delete, name='categoria_delete'),

    # Autores
    path('autores/', views.autor_list, name='autor_list'),
    path('autores/nuevo/', views.autor_create, name='autor_create'),
    path('autores/<int:pk>/editar/', views.autor_edit, name='autor_edit'),
    path('autores/<int:pk>/eliminar/', views.autor_delete, name='autor_delete'),

    # Libros
    path('libros/', views.libro_list, name='libro_list'),
    path('libros/nuevo/', views.libro_create, name='libro_create'),
    path('libros/<int:pk>/', views.libro_detail, name='libro_detail'),
    path('libros/<int:pk>/editar/', views.libro_edit, name='libro_edit'),
    path('libros/<int:pk>/eliminar/', views.libro_delete, name='libro_delete'),

    # Préstamos
    path('prestamos/', views.prestamo_list, name='prestamo_list'),
    path('prestamos/nuevo/', views.prestamo_create, name='prestamo_create'),
    path('prestamos/<int:pk>/', views.prestamo_detail, name='prestamo_detail'),
    path('prestamos/solicitar/<int:libro_id>/', views.prestamo_solicitar, name='prestamo_solicitar'),
    path('prestamos/<int:pk>/estado/', views.prestamo_cambiar_estado, name='prestamo_cambiar_estado'),

    # Historial
    path('historial/', views.historial_list, name='historial_list'),

    # Reportes
    path('reportes/prestamos/', views.reporte_prestamos, name='reporte_prestamos'),
    path('reportes/prestamos/csv/', views.exportar_prestamos_csv, name='exportar_prestamos_csv'),
    path('reportes/prestamos/pdf/', views.exportar_prestamos_pdf, name='exportar_prestamos_pdf'),

    # API
    path('api/', include(router.urls)),
]

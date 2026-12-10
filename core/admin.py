from django.contrib import admin
from .models import Categoria, Autor, Libro, Prestamo, Historial, PerfilUsuario


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'activa', 'fecha_creacion']
    list_filter = ['activa']
    search_fields = ['nombre']


@admin.register(Autor)
class AutorAdmin(admin.ModelAdmin):
    list_display = ['apellido', 'nombre', 'nacionalidad']
    search_fields = ['nombre', 'apellido']


class LibroAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'categoria', 'estado', 'ejemplares_disponibles', 'cantidad_ejemplares']
    list_filter = ['estado', 'categoria']
    search_fields = ['titulo', 'isbn']
    filter_horizontal = ['autores']


admin.site.register(Libro, LibroAdmin)


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ['libro', 'usuario', 'estado', 'fecha_solicitud', 'fecha_devolucion_esperada']
    list_filter = ['estado']
    search_fields = ['libro__titulo', 'usuario__username']
    date_hierarchy = 'fecha_solicitud'


@admin.register(Historial)
class HistorialAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'tipo', 'descripcion', 'fecha']
    list_filter = ['tipo']
    search_fields = ['descripcion', 'usuario__username']
    date_hierarchy = 'fecha'
    readonly_fields = ['usuario', 'tipo', 'descripcion', 'modelo_afectado', 'objeto_id', 'fecha', 'ip']


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ['user', 'rol', 'telefono', 'activo']
    list_filter = ['rol', 'activo']
    search_fields = ['user__username', 'user__email']

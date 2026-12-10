from rest_framework import serializers
from .models import Libro, Categoria, Autor, Prestamo
from django.contrib.auth.models import User


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'descripcion', 'activa']


class AutorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Autor
        fields = ['id', 'nombre', 'apellido', 'nacionalidad']


class LibroSerializer(serializers.ModelSerializer):
    categoria = CategoriaSerializer(read_only=True)
    categoria_id = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.all(), source='categoria', write_only=True
    )
    autores = AutorSerializer(many=True, read_only=True)
    autores_ids = serializers.PrimaryKeyRelatedField(
        queryset=Autor.objects.all(), source='autores', many=True, write_only=True, required=False
    )

    class Meta:
        model = Libro
        fields = [
            'id', 'titulo', 'isbn', 'categoria', 'categoria_id',
            'autores', 'autores_ids', 'anio_publicacion', 'editorial',
            'cantidad_ejemplares', 'ejemplares_disponibles', 'estado',
            'descripcion', 'fecha_registro'
        ]


class PrestamoSerializer(serializers.ModelSerializer):
    libro_titulo = serializers.CharField(source='libro.titulo', read_only=True)
    usuario_nombre = serializers.CharField(source='usuario.username', read_only=True)

    class Meta:
        model = Prestamo
        fields = [
            'id', 'libro', 'libro_titulo', 'usuario', 'usuario_nombre',
            'fecha_solicitud', 'fecha_prestamo', 'fecha_devolucion_esperada',
            'estado', 'observaciones', 'dias_prestamo'
        ]
        read_only_fields = ['fecha_solicitud']

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.contrib.auth.models import User
from .models import Libro, Categoria, Autor, Prestamo
from .serializers import LibroSerializer, CategoriaSerializer, AutorSerializer, PrestamoSerializer


class LibroViewSet(viewsets.ModelViewSet):
    """
    API endpoint para libros.
    GET /api/libros/          -> Lista de libros
    POST /api/libros/         -> Crear libro
    GET /api/libros/{id}/     -> Detalle
    """
    queryset = Libro.objects.select_related('categoria').prefetch_related('autores').all()
    serializer_class = LibroSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get('q')
        categoria = self.request.query_params.get('categoria')
        estado = self.request.query_params.get('estado')
        if q:
            qs = qs.filter(titulo__icontains=q)
        if categoria:
            qs = qs.filter(categoria_id=categoria)
        if estado:
            qs = qs.filter(estado=estado)
        return qs

    def perform_create(self, serializer):
        serializer.save()


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Categoria.objects.filter(activa=True)
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated]


class AutorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Autor.objects.all()
    serializer_class = AutorSerializer
    permission_classes = [IsAuthenticated]


class PrestamoViewSet(viewsets.ModelViewSet):
    serializer_class = PrestamoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']  # Solo GET y POST

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or (hasattr(user, 'perfil') and user.perfil.es_bibliotecario):
            return Prestamo.objects.select_related('libro', 'usuario').all()
        return Prestamo.objects.filter(usuario=user).select_related('libro')

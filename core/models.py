from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    activa = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Autor(models.Model):
    nombre = models.CharField(max_length=150)
    apellido = models.CharField(max_length=150)
    nacionalidad = models.CharField(max_length=100, blank=True)
    biografia = models.TextField(blank=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = 'Autor'
        verbose_name_plural = 'Autores'
        ordering = ['apellido', 'nombre']
        unique_together = ['nombre', 'apellido']

    def __str__(self):
        return f"{self.apellido}, {self.nombre}"

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class Libro(models.Model):
    ESTADO_CHOICES = [
        ('disponible', 'Disponible'),
        ('prestado', 'Prestado'),
        ('reservado', 'Reservado'),
        ('mantenimiento', 'En Mantenimiento'),
    ]

    titulo = models.CharField(max_length=255)
    isbn = models.CharField(max_length=20, unique=True, blank=True, null=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='libros')
    autores = models.ManyToManyField(Autor, related_name='libros')
    anio_publicacion = models.PositiveIntegerField(null=True, blank=True)
    editorial = models.CharField(max_length=150, blank=True)
    cantidad_ejemplares = models.PositiveIntegerField(default=1)
    ejemplares_disponibles = models.PositiveIntegerField(default=1)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='disponible')
    descripcion = models.TextField(blank=True)
    portada = models.ImageField(upload_to='portadas/', blank=True, null=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Libro'
        verbose_name_plural = 'Libros'
        ordering = ['titulo']

    def __str__(self):
        return self.titulo

    def clean(self):
        if self.ejemplares_disponibles > self.cantidad_ejemplares:
            raise ValidationError('Los ejemplares disponibles no pueden superar la cantidad total.')
        if self.ejemplares_disponibles < 0:
            raise ValidationError('Los ejemplares disponibles no pueden ser negativos.')

    def save(self, *args, **kwargs):
        if self.ejemplares_disponibles == 0:
            self.estado = 'prestado'
        elif self.estado == 'prestado' and self.ejemplares_disponibles > 0:
            self.estado = 'disponible'
        super().save(*args, **kwargs)

    @property
    def esta_disponible(self):
        return self.ejemplares_disponibles > 0 and self.estado == 'disponible'


class Prestamo(models.Model):
    ESTADO_CHOICES = [
        ('solicitado', 'Solicitado'),
        ('prestado', 'Prestado'),
        ('devuelto', 'Devuelto'),
        ('atrasado', 'Atrasado'),
        ('cancelado', 'Cancelado'),
    ]

    libro = models.ForeignKey(Libro, on_delete=models.PROTECT, related_name='prestamos')
    usuario = models.ForeignKey(User, on_delete=models.PROTECT, related_name='prestamos')
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_prestamo = models.DateTimeField(null=True, blank=True)
    fecha_devolucion_esperada = models.DateField(null=True, blank=True)
    fecha_devolucion_real = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='solicitado')
    observaciones = models.TextField(blank=True)
    dias_prestamo = models.PositiveIntegerField(default=14)

    class Meta:
        verbose_name = 'Préstamo'
        verbose_name_plural = 'Préstamos'
        ordering = ['-fecha_solicitud']

    def __str__(self):
        return f"{self.libro.titulo} - {self.usuario.username} ({self.get_estado_display()})"

    def clean(self):
        # Regla de negocio 1: no permitir préstamo si no hay ejemplares
        if self.estado in ['solicitado', 'prestado'] and self.libro.ejemplares_disponibles <= 0:
            if not self.pk:
                raise ValidationError('No hay ejemplares disponibles de este libro.')

        # Regla de negocio 2: un usuario no puede tener más de 3 préstamos activos
        if self.estado in ['solicitado', 'prestado', 'atrasado']:
            prestamos_activos = Prestamo.objects.filter(
                usuario=self.usuario,
                estado__in=['solicitado', 'prestado', 'atrasado']
            ).exclude(pk=self.pk).count()
            if prestamos_activos >= 3:
                raise ValidationError('El usuario ya tiene el máximo de 3 préstamos activos.')

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_estado = None
        if not is_new:
            old = Prestamo.objects.get(pk=self.pk)
            old_estado = old.estado

        # Al pasar a prestado
        if self.estado == 'prestado' and (is_new or old_estado != 'prestado'):
            if self.libro.ejemplares_disponibles > 0:
                self.libro.ejemplares_disponibles -= 1
                self.libro.save()
            if not self.fecha_prestamo:
                self.fecha_prestamo = timezone.now()
            if not self.fecha_devolucion_esperada:
                self.fecha_devolucion_esperada = (timezone.now() + timedelta(days=self.dias_prestamo)).date()

        # Al devolver
        if self.estado == 'devuelto' and old_estado != 'devuelto':
            self.libro.ejemplares_disponibles += 1
            self.libro.save()
            self.fecha_devolucion_real = timezone.now()

        # Marcar atrasado automáticamente
        if self.estado == 'prestado' and self.fecha_devolucion_esperada:
            if timezone.now().date() > self.fecha_devolucion_esperada:
                self.estado = 'atrasado'

        super().save(*args, **kwargs)


class Historial(models.Model):
    TIPO_CHOICES = [
        ('crear', 'Creación'),
        ('editar', 'Modificación'),
        ('eliminar', 'Eliminación'),
        ('estado', 'Cambio de Estado'),
        ('prestamo', 'Préstamo'),
        ('devolucion', 'Devolución'),
        ('login', 'Inicio de Sesión'),
        ('otro', 'Otro'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='historial')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    descripcion = models.TextField()
    modelo_afectado = models.CharField(max_length=50, blank=True)
    objeto_id = models.PositiveIntegerField(null=True, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        verbose_name = 'Historial'
        verbose_name_plural = 'Historial de Operaciones'
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.usuario} - {self.fecha.strftime('%d/%m/%Y %H:%M')}"


class PerfilUsuario(models.Model):
    ROL_CHOICES = [
        ('admin', 'Administrador'),
        ('bibliotecario', 'Bibliotecario'),
        ('lector', 'Lector'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    rol = models.CharField(max_length=20, choices=ROL_CHOICES, default='lector')
    telefono = models.CharField(max_length=20, blank=True)
    direccion = models.CharField(max_length=255, blank=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    foto = models.ImageField(upload_to='perfiles/', blank=True, null=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Perfil de Usuario'
        verbose_name_plural = 'Perfiles de Usuario'

    def __str__(self):
        return f"{self.user.username} ({self.get_rol_display()})"

    @property
    def es_admin(self):
        return self.rol == 'admin' or self.user.is_superuser

    @property
    def es_bibliotecario(self):
        return self.rol in ['admin', 'bibliotecario'] or self.user.is_superuser

    @property
    def es_lector(self):
        return self.rol == 'lector'

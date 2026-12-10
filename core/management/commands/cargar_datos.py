from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import Categoria, Autor, Libro, Prestamo, PerfilUsuario, Historial
from django.utils import timezone
from datetime import timedelta
import random


class Command(BaseCommand):
    help = 'Carga datos de demostración para el sistema de biblioteca'

    def _crear_usuario(self, username, password, email, first_name, last_name,
                       is_staff=False, is_superuser=False, rol='lector', telefono=''):
        """Crea o actualiza un usuario de forma segura."""
        try:
            user = User.objects.get(username=username)
            user.set_password(password)
            user.email = email
            user.first_name = first_name
            user.last_name = last_name
            user.is_staff = is_staff
            user.is_superuser = is_superuser
            user.save()
        except User.DoesNotExist:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            user.is_staff = is_staff
            user.is_superuser = is_superuser
            user.save()

        perfil, _ = PerfilUsuario.objects.get_or_create(
            user=user,
            defaults={'rol': rol, 'telefono': telefono}
        )
        if perfil.rol != rol:
            perfil.rol = rol
            if telefono:
                perfil.telefono = telefono
            perfil.save()

        return user

    def handle(self, *args, **options):
        self.stdout.write('Cargando datos de demostración...')

        # ---------- Usuarios y perfiles ----------
        admin_user = self._crear_usuario(
            username='admin',
            password='admin123',
            email='admin@biblioteca.cl',
            first_name='Admin',
            last_name='Sistema',
            is_staff=True,
            is_superuser=True,
            rol='admin',
        )

        biblio = self._crear_usuario(
            username='bibliotecario',
            password='biblio123',
            email='biblio@biblioteca.cl',
            first_name='María',
            last_name='González',
            rol='bibliotecario',
            telefono='+56912345678',
        )

        lector1 = self._crear_usuario(
            username='lector1',
            password='lector123',
            email='juan@mail.cl',
            first_name='Juan',
            last_name='Pérez',
            rol='lector',
        )

        lector2 = self._crear_usuario(
            username='lector2',
            password='lector123',
            email='ana@mail.cl',
            first_name='Ana',
            last_name='Silva',
            rol='lector',
        )

        # ---------- Categorías ----------
        cats_data = [
            ('Novela', 'Obras de ficción narrativa'),
            ('Ciencia', 'Libros de divulgación científica'),
            ('Historia', 'Libros de historia universal y chilena'),
            ('Tecnología', 'Informática, programación y tecnología'),
            ('Infantil', 'Literatura para niños y jóvenes'),
            ('Poesía', 'Colecciones de poesía'),
        ]
        categorias = {}
        for nombre, desc in cats_data:
            cat, _ = Categoria.objects.get_or_create(
                nombre=nombre,
                defaults={'descripcion': desc, 'activa': True}
            )
            categorias[nombre] = cat

        # ---------- Autores ----------
        autores_data = [
            ('Gabriel', 'García Márquez', 'Colombia'),
            ('Isabel', 'Allende', 'Chile'),
            ('Mario', 'Vargas Llosa', 'Perú'),
            ('Jorge Luis', 'Borges', 'Argentina'),
            ('Pablo', 'Neruda', 'Chile'),
            ('Stephen', 'Hawking', 'Reino Unido'),
            ('Yuval Noah', 'Harari', 'Israel'),
            ('Robert C.', 'Martin', 'Estados Unidos'),
        ]
        autores = []
        for nombre, apellido, nac in autores_data:
            a, _ = Autor.objects.get_or_create(
                nombre=nombre,
                apellido=apellido,
                defaults={'nacionalidad': nac}
            )
            autores.append(a)

        # ---------- Libros ----------
        libros_data = [
            ('Cien años de soledad', '9780307474728', 'Novela', [0], 1967, 'Editorial Sudamericana', 3),
            ('La casa de los espíritus', '9781501117015', 'Novela', [1], 1982, 'Plaza & Janés', 2),
            ('La ciudad y los perros', '9788466331845', 'Novela', [2], 1963, 'Seix Barral', 2),
            ('Ficciones', '9788426405265', 'Novela', [3], 1944, 'Emecé', 1),
            ('Veinte poemas de amor', '9788437602035', 'Poesía', [4], 1924, 'Nascimento', 4),
            ('Breve historia del tiempo', '9780553380163', 'Ciencia', [5], 1988, 'Bantam', 2),
            ('Sapiens', '9780062316097', 'Historia', [6], 2011, 'Debate', 3),
            ('Clean Code', '9780132350884', 'Tecnología', [7], 2008, 'Prentice Hall', 2),
            ('El principito', '9780156013987', 'Infantil', [], 1943, 'Reynal & Hitchcock', 5),
            ('Rayuela', '9788437604572', 'Novela', [3], 1963, 'Sudamericana', 1),
        ]

        for titulo, isbn, cat_name, autor_idxs, anio, editorial, cant in libros_data:
            libro, created = Libro.objects.get_or_create(
                isbn=isbn,
                defaults={
                    'titulo': titulo,
                    'categoria': categorias[cat_name],
                    'anio_publicacion': anio,
                    'editorial': editorial,
                    'cantidad_ejemplares': cant,
                    'ejemplares_disponibles': cant,
                    'estado': 'disponible',
                }
            )
            if created:
                for idx in autor_idxs:
                    if 0 <= idx < len(autores):
                        libro.autores.add(autores[idx])

        # ---------- Algunos préstamos de ejemplo ----------
        libros = list(Libro.objects.filter(ejemplares_disponibles__gt=0))
        usuarios = [lector1, lector2]
        estados = ['solicitado', 'prestado', 'devuelto', 'atrasado']

        # Limpiar préstamos previos de demo para no acumular
        Prestamo.objects.filter(usuario__in=usuarios).delete()

        for i in range(8):
            if not libros:
                break
            libro = random.choice(libros)
            usuario = random.choice(usuarios)
            estado = random.choice(estados)

            p = Prestamo(
                libro=libro,
                usuario=usuario,
                estado='solicitado',
                dias_prestamo=14,
            )

            if estado in ['prestado', 'atrasado', 'devuelto']:
                p.fecha_prestamo = timezone.now() - timedelta(days=random.randint(5, 30))
                p.fecha_devolucion_esperada = (p.fecha_prestamo + timedelta(days=14)).date()
            if estado == 'devuelto':
                p.fecha_devolucion_real = p.fecha_prestamo + timedelta(days=random.randint(5, 20))
            if estado == 'atrasado':
                p.fecha_devolucion_esperada = (timezone.now() - timedelta(days=5)).date()

            try:
                p.save()
                if estado != 'solicitado':
                    Prestamo.objects.filter(pk=p.pk).update(
                        estado=estado,
                        fecha_prestamo=p.fecha_prestamo,
                        fecha_devolucion_esperada=p.fecha_devolucion_esperada,
                        fecha_devolucion_real=p.fecha_devolucion_real,
                    )
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'No se pudo crear préstamo de ejemplo: {e}'))

        # Historial inicial
        Historial.objects.get_or_create(
            usuario=admin_user,
            tipo='otro',
            descripcion='Carga inicial de datos de demostración del sistema',
        )

        self.stdout.write(self.style.SUCCESS('Datos cargados correctamente.'))
        self.stdout.write('')
        self.stdout.write('Usuarios de prueba:')
        self.stdout.write('  admin / admin123          (Administrador)')
        self.stdout.write('  bibliotecario / biblio123 (Bibliotecario)')
        self.stdout.write('  lector1 / lector123       (Lector)')
        self.stdout.write('  lector2 / lector123       (Lector)')

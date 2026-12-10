from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from datetime import timedelta
import csv
import json

from .models import Categoria, Autor, Libro, Prestamo, Historial, PerfilUsuario
from .forms import (
    RegistroUsuarioForm, PerfilForm, CategoriaForm, AutorForm, LibroForm,
    PrestamoForm, CambiarEstadoPrestamoForm, BusquedaLibroForm, BusquedaPrestamoForm
)


# ==================== UTILIDADES ====================

def registrar_historial(usuario, tipo, descripcion, modelo='', objeto_id=None, request=None):
    ip = None
    if request:
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded.split(',')[0] if x_forwarded else request.META.get('REMOTE_ADDR')
    Historial.objects.create(
        usuario=usuario,
        tipo=tipo,
        descripcion=descripcion,
        modelo_afectado=modelo,
        objeto_id=objeto_id,
        ip=ip
    )


def es_admin(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    try:
        return user.perfil.es_admin
    except Exception:
        return False


def es_bibliotecario(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    try:
        return user.perfil.es_bibliotecario
    except Exception:
        return False


def get_or_create_perfil(user):
    perfil, created = PerfilUsuario.objects.get_or_create(user=user)
    return perfil


# ==================== AUTH ====================

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            get_or_create_perfil(user)
            registrar_historial(user, 'login', f'Inicio de sesión de {user.username}', request=request)
            messages.success(request, f'¡Bienvenido/a, {user.get_full_name() or user.username}!')
            return redirect('dashboard')
        messages.error(request, 'Usuario o contraseña incorrectos.')
    else:
        form = AuthenticationForm()
    return render(request, 'core/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Sesión cerrada correctamente.')
    return redirect('login')


def registro_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save()
            PerfilUsuario.objects.create(user=user, rol='lector')
            registrar_historial(user, 'crear', f'Registro de nuevo usuario: {user.username}', 'User', user.id, request)
            messages.success(request, 'Cuenta creada exitosamente. Ya puedes iniciar sesión.')
            return redirect('login')
    else:
        form = RegistroUsuarioForm()
    return render(request, 'core/registro.html', {'form': form})


# ==================== DASHBOARD ====================

@login_required
def dashboard(request):
    total_libros = Libro.objects.count()
    total_prestamos = Prestamo.objects.count()
    prestamos_activos = Prestamo.objects.filter(estado__in=['prestado', 'atrasado']).count()
    prestamos_atrasados = Prestamo.objects.filter(estado='atrasado').count()
    total_usuarios = User.objects.filter(is_active=True).count()
    total_categorias = Categoria.objects.filter(activa=True).count()
    libros_disponibles = Libro.objects.filter(ejemplares_disponibles__gt=0).count()

    # Gráfico: préstamos por estado
    prestamos_por_estado = (
        Prestamo.objects.values('estado')
        .annotate(total=Count('id'))
        .order_by('estado')
    )
    estados_labels = [p['estado'].capitalize() for p in prestamos_por_estado]
    estados_data = [p['total'] for p in prestamos_por_estado]

    # Gráfico: libros por categoría
    libros_por_cat = (
        Libro.objects.values('categoria__nombre')
        .annotate(total=Count('id'))
        .order_by('-total')[:6]
    )
    cat_labels = [c['categoria__nombre'] for c in libros_por_cat]
    cat_data = [c['total'] for c in libros_por_cat]

    # Actividad reciente
    actividad_reciente = Historial.objects.select_related('usuario')[:10]

    # Préstamos del usuario (si es lector)
    mis_prestamos = []
    if not es_bibliotecario(request.user):
        mis_prestamos = Prestamo.objects.filter(usuario=request.user).select_related('libro')[:5]

    context = {
        'total_libros': total_libros,
        'total_prestamos': total_prestamos,
        'prestamos_activos': prestamos_activos,
        'prestamos_atrasados': prestamos_atrasados,
        'total_usuarios': total_usuarios,
        'total_categorias': total_categorias,
        'libros_disponibles': libros_disponibles,
        'estados_labels': json.dumps(estados_labels),
        'estados_data': json.dumps(estados_data),
        'cat_labels': json.dumps(cat_labels),
        'cat_data': json.dumps(cat_data),
        'actividad_reciente': actividad_reciente,
        'mis_prestamos': mis_prestamos,
    }
    return render(request, 'core/dashboard.html', context)


# ==================== PERFIL ====================

@login_required
def perfil_view(request):
    perfil = get_or_create_perfil(request.user)
    if request.method == 'POST':
        form = PerfilForm(request.POST, request.FILES, instance=perfil)
        if form.is_valid():
            perfil = form.save(commit=False)
            user = request.user
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.email = form.cleaned_data['email']
            user.save()
            perfil.save()
            registrar_historial(request.user, 'editar', 'Actualización de perfil de usuario', 'PerfilUsuario', perfil.id, request)
            messages.success(request, 'Perfil actualizado correctamente.')
            return redirect('perfil')
    else:
        form = PerfilForm(instance=perfil)
    return render(request, 'core/perfil.html', {'form': form, 'perfil': perfil})


@login_required
def cambiar_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Contraseña actualizada correctamente.')
            return redirect('perfil')
        else:
            messages.error(request, 'Por favor corrige los errores.')
    else:
        form = PasswordChangeForm(request.user)
    for field in form.fields.values():
        field.widget.attrs.update({'class': 'form-control'})
    return render(request, 'core/cambiar_password.html', {'form': form})


# ==================== CATEGORÍAS ====================

@login_required
@user_passes_test(es_bibliotecario)
def categoria_list(request):
    categorias = Categoria.objects.all()
    return render(request, 'core/categoria_list.html', {'categorias': categorias})


@login_required
@user_passes_test(es_bibliotecario)
def categoria_create(request):
    if request.method == 'POST':
        form = CategoriaForm(request.POST)
        if form.is_valid():
            obj = form.save()
            registrar_historial(request.user, 'crear', f'Creó categoría: {obj.nombre}', 'Categoria', obj.id, request)
            messages.success(request, 'Categoría creada correctamente.')
            return redirect('categoria_list')
    else:
        form = CategoriaForm()
    return render(request, 'core/categoria_form.html', {'form': form, 'titulo': 'Nueva Categoría'})


@login_required
@user_passes_test(es_bibliotecario)
def categoria_edit(request, pk):
    obj = get_object_or_404(Categoria, pk=pk)
    if request.method == 'POST':
        form = CategoriaForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            registrar_historial(request.user, 'editar', f'Editó categoría: {obj.nombre}', 'Categoria', obj.id, request)
            messages.success(request, 'Categoría actualizada.')
            return redirect('categoria_list')
    else:
        form = CategoriaForm(instance=obj)
    return render(request, 'core/categoria_form.html', {'form': form, 'titulo': 'Editar Categoría'})


@login_required
@user_passes_test(es_admin)
def categoria_delete(request, pk):
    obj = get_object_or_404(Categoria, pk=pk)
    if request.method == 'POST':
        nombre = obj.nombre
        obj.delete()
        registrar_historial(request.user, 'eliminar', f'Eliminó categoría: {nombre}', 'Categoria', pk, request)
        messages.success(request, 'Categoría eliminada.')
        return redirect('categoria_list')
    return render(request, 'core/confirm_delete.html', {'objeto': obj, 'tipo': 'categoría'})


# ==================== AUTORES ====================

@login_required
@user_passes_test(es_bibliotecario)
def autor_list(request):
    autores = Autor.objects.all()
    q = request.GET.get('q', '')
    if q:
        autores = autores.filter(Q(nombre__icontains=q) | Q(apellido__icontains=q))
    paginator = Paginator(autores, 10)
    page = request.GET.get('page')
    autores = paginator.get_page(page)
    return render(request, 'core/autor_list.html', {'autores': autores, 'q': q})


@login_required
@user_passes_test(es_bibliotecario)
def autor_create(request):
    if request.method == 'POST':
        form = AutorForm(request.POST)
        if form.is_valid():
            obj = form.save()
            registrar_historial(request.user, 'crear', f'Creó autor: {obj}', 'Autor', obj.id, request)
            messages.success(request, 'Autor creado correctamente.')
            return redirect('autor_list')
    else:
        form = AutorForm()
    return render(request, 'core/autor_form.html', {'form': form, 'titulo': 'Nuevo Autor'})


@login_required
@user_passes_test(es_bibliotecario)
def autor_edit(request, pk):
    obj = get_object_or_404(Autor, pk=pk)
    if request.method == 'POST':
        form = AutorForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            registrar_historial(request.user, 'editar', f'Editó autor: {obj}', 'Autor', obj.id, request)
            messages.success(request, 'Autor actualizado.')
            return redirect('autor_list')
    else:
        form = AutorForm(instance=obj)
    return render(request, 'core/autor_form.html', {'form': form, 'titulo': 'Editar Autor'})


@login_required
@user_passes_test(es_admin)
def autor_delete(request, pk):
    obj = get_object_or_404(Autor, pk=pk)
    if request.method == 'POST':
        nombre = str(obj)
        obj.delete()
        registrar_historial(request.user, 'eliminar', f'Eliminó autor: {nombre}', 'Autor', pk, request)
        messages.success(request, 'Autor eliminado.')
        return redirect('autor_list')
    return render(request, 'core/confirm_delete.html', {'objeto': obj, 'tipo': 'autor'})


# ==================== LIBROS ====================

@login_required
def libro_list(request):
    form = BusquedaLibroForm(request.GET or None)
    libros = Libro.objects.select_related('categoria').prefetch_related('autores').all()

    if form.is_valid():
        q = form.cleaned_data.get('q')
        categoria = form.cleaned_data.get('categoria')
        estado = form.cleaned_data.get('estado')
        if q:
            libros = libros.filter(
                Q(titulo__icontains=q) |
                Q(isbn__icontains=q) |
                Q(autores__nombre__icontains=q) |
                Q(autores__apellido__icontains=q)
            ).distinct()
        if categoria:
            libros = libros.filter(categoria=categoria)
        if estado:
            libros = libros.filter(estado=estado)

    paginator = Paginator(libros, 12)
    page = request.GET.get('page')
    libros = paginator.get_page(page)
    return render(request, 'core/libro_list.html', {'libros': libros, 'form': form})


@login_required
def libro_detail(request, pk):
    libro = get_object_or_404(Libro.objects.select_related('categoria').prefetch_related('autores'), pk=pk)
    return render(request, 'core/libro_detail.html', {'libro': libro})


@login_required
@user_passes_test(es_bibliotecario)
def libro_create(request):
    if request.method == 'POST':
        form = LibroForm(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save()
            registrar_historial(request.user, 'crear', f'Creó libro: {obj.titulo}', 'Libro', obj.id, request)
            messages.success(request, 'Libro registrado correctamente.')
            return redirect('libro_list')
    else:
        form = LibroForm()
    return render(request, 'core/libro_form.html', {'form': form, 'titulo': 'Nuevo Libro'})


@login_required
@user_passes_test(es_bibliotecario)
def libro_edit(request, pk):
    obj = get_object_or_404(Libro, pk=pk)
    if request.method == 'POST':
        form = LibroForm(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            form.save()
            registrar_historial(request.user, 'editar', f'Editó libro: {obj.titulo}', 'Libro', obj.id, request)
            messages.success(request, 'Libro actualizado.')
            return redirect('libro_detail', pk=pk)
    else:
        form = LibroForm(instance=obj)
    return render(request, 'core/libro_form.html', {'form': form, 'titulo': 'Editar Libro'})


@login_required
@user_passes_test(es_admin)
def libro_delete(request, pk):
    obj = get_object_or_404(Libro, pk=pk)
    if request.method == 'POST':
        titulo = obj.titulo
        obj.delete()
        registrar_historial(request.user, 'eliminar', f'Eliminó libro: {titulo}', 'Libro', pk, request)
        messages.success(request, 'Libro eliminado.')
        return redirect('libro_list')
    return render(request, 'core/confirm_delete.html', {'objeto': obj, 'tipo': 'libro'})


# ==================== PRÉSTAMOS ====================

@login_required
def prestamo_list(request):
    form = BusquedaPrestamoForm(request.GET or None)
    if es_bibliotecario(request.user):
        prestamos = Prestamo.objects.select_related('libro', 'usuario').all()
    else:
        prestamos = Prestamo.objects.filter(usuario=request.user).select_related('libro')

    if form.is_valid():
        q = form.cleaned_data.get('q')
        estado = form.cleaned_data.get('estado')
        if q:
            prestamos = prestamos.filter(
                Q(libro__titulo__icontains=q) |
                Q(usuario__username__icontains=q) |
                Q(usuario__first_name__icontains=q)
            )
        if estado:
            prestamos = prestamos.filter(estado=estado)

    paginator = Paginator(prestamos, 15)
    page = request.GET.get('page')
    prestamos = paginator.get_page(page)
    return render(request, 'core/prestamo_list.html', {'prestamos': prestamos, 'form': form})


@login_required
def prestamo_detail(request, pk):
    prestamo = get_object_or_404(Prestamo.objects.select_related('libro', 'usuario'), pk=pk)
    if not es_bibliotecario(request.user) and prestamo.usuario != request.user:
        messages.error(request, 'No tienes permiso para ver este préstamo.')
        return redirect('prestamo_list')
    return render(request, 'core/prestamo_detail.html', {'prestamo': prestamo})


@login_required
def prestamo_solicitar(request, libro_id):
    libro = get_object_or_404(Libro, pk=libro_id)
    if not libro.esta_disponible:
        messages.error(request, 'Este libro no está disponible actualmente.')
        return redirect('libro_detail', pk=libro_id)

    # Verificar regla de negocio
    activos = Prestamo.objects.filter(
        usuario=request.user,
        estado__in=['solicitado', 'prestado', 'atrasado']
    ).count()
    if activos >= 3:
        messages.error(request, 'Ya tienes el máximo de 3 préstamos activos.')
        return redirect('libro_detail', pk=libro_id)

    if request.method == 'POST':
        prestamo = Prestamo(
            libro=libro,
            usuario=request.user,
            estado='solicitado',
            dias_prestamo=14
        )
        try:
            prestamo.full_clean()
            prestamo.save()
            registrar_historial(
                request.user, 'prestamo',
                f'Solicitó préstamo de: {libro.titulo}',
                'Prestamo', prestamo.id, request
            )
            messages.success(request, 'Solicitud de préstamo enviada correctamente.')
            return redirect('prestamo_list')
        except Exception as e:
            messages.error(request, str(e))
    return render(request, 'core/prestamo_solicitar.html', {'libro': libro})


@login_required
@user_passes_test(es_bibliotecario)
def prestamo_create(request):
    if request.method == 'POST':
        form = PrestamoForm(request.POST)
        if form.is_valid():
            try:
                obj = form.save(commit=False)
                obj.full_clean()
                obj.save()
                registrar_historial(
                    request.user, 'prestamo',
                    f'Registró préstamo: {obj.libro.titulo} a {obj.usuario.username}',
                    'Prestamo', obj.id, request
                )
                messages.success(request, 'Préstamo registrado.')
                return redirect('prestamo_list')
            except Exception as e:
                messages.error(request, str(e))
    else:
        form = PrestamoForm()
    return render(request, 'core/prestamo_form.html', {'form': form, 'titulo': 'Nuevo Préstamo'})


@login_required
@user_passes_test(es_bibliotecario)
def prestamo_cambiar_estado(request, pk):
    prestamo = get_object_or_404(Prestamo, pk=pk)
    if request.method == 'POST':
        form = CambiarEstadoPrestamoForm(request.POST, instance=prestamo)
        if form.is_valid():
            old_estado = prestamo.estado
            obj = form.save()
            registrar_historial(
                request.user, 'estado',
                f'Cambió estado de préstamo #{obj.id} de {old_estado} a {obj.estado}',
                'Prestamo', obj.id, request
            )
            messages.success(request, f'Estado actualizado a: {obj.get_estado_display()}')
            return redirect('prestamo_detail', pk=pk)
    else:
        form = CambiarEstadoPrestamoForm(instance=prestamo)
    return render(request, 'core/prestamo_estado.html', {'form': form, 'prestamo': prestamo})


# ==================== HISTORIAL ====================

@login_required
@user_passes_test(es_bibliotecario)
def historial_list(request):
    historial = Historial.objects.select_related('usuario').all()
    tipo = request.GET.get('tipo', '')
    if tipo:
        historial = historial.filter(tipo=tipo)
    paginator = Paginator(historial, 20)
    page = request.GET.get('page')
    historial = paginator.get_page(page)
    return render(request, 'core/historial_list.html', {
        'historial': historial,
        'tipos': Historial.TIPO_CHOICES,
        'tipo_filtro': tipo
    })


# ==================== REPORTES ====================

@login_required
@user_passes_test(es_bibliotecario)
def reporte_prestamos(request):
    estado = request.GET.get('estado', '')
    fecha_desde = request.GET.get('fecha_desde', '')
    fecha_hasta = request.GET.get('fecha_hasta', '')

    prestamos = Prestamo.objects.select_related('libro', 'usuario').all()
    if estado:
        prestamos = prestamos.filter(estado=estado)
    if fecha_desde:
        prestamos = prestamos.filter(fecha_solicitud__date__gte=fecha_desde)
    if fecha_hasta:
        prestamos = prestamos.filter(fecha_solicitud__date__lte=fecha_hasta)

    context = {
        'prestamos': prestamos,
        'estado': estado,
        'fecha_desde': fecha_desde,
        'fecha_hasta': fecha_hasta,
        'estados': Prestamo.ESTADO_CHOICES,
    }
    return render(request, 'core/reporte_prestamos.html', context)


@login_required
@user_passes_test(es_bibliotecario)
def exportar_prestamos_csv(request):
    estado = request.GET.get('estado', '')
    prestamos = Prestamo.objects.select_related('libro', 'usuario').all()
    if estado:
        prestamos = prestamos.filter(estado=estado)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="reporte_prestamos.csv"'
    response.write('\ufeff')  # BOM for Excel

    writer = csv.writer(response)
    writer.writerow(['ID', 'Libro', 'Usuario', 'Estado', 'Fecha Solicitud', 'Fecha Préstamo', 'Fecha Devolución Esperada', 'Fecha Devolución Real'])
    for p in prestamos:
        writer.writerow([
            p.id,
            p.libro.titulo,
            p.usuario.get_full_name() or p.usuario.username,
            p.get_estado_display(),
            p.fecha_solicitud.strftime('%d/%m/%Y %H:%M'),
            p.fecha_prestamo.strftime('%d/%m/%Y %H:%M') if p.fecha_prestamo else '',
            p.fecha_devolucion_esperada.strftime('%d/%m/%Y') if p.fecha_devolucion_esperada else '',
            p.fecha_devolucion_real.strftime('%d/%m/%Y %H:%M') if p.fecha_devolucion_real else '',
        ])
    return response


@login_required
@user_passes_test(es_bibliotecario)
def exportar_prestamos_pdf(request):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from io import BytesIO

    estado = request.GET.get('estado', '')
    prestamos = Prestamo.objects.select_related('libro', 'usuario').all()
    if estado:
        prestamos = prestamos.filter(estado=estado)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("Reporte de Préstamos - Sistema de Biblioteca", styles['Title']))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Generado: {timezone.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 12))

    data = [['ID', 'Libro', 'Usuario', 'Estado', 'Solicitud', 'Préstamo', 'Dev. Esperada']]
    for p in prestamos[:100]:  # Limit for PDF
        data.append([
            str(p.id),
            p.libro.titulo[:40],
            (p.usuario.get_full_name() or p.usuario.username)[:25],
            p.get_estado_display(),
            p.fecha_solicitud.strftime('%d/%m/%Y'),
            p.fecha_prestamo.strftime('%d/%m/%Y') if p.fecha_prestamo else '-',
            p.fecha_devolucion_esperada.strftime('%d/%m/%Y') if p.fecha_devolucion_esperada else '-',
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
    ]))
    elements.append(table)
    doc.build(elements)

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="reporte_prestamos.pdf"'
    return response


# ==================== API REST ====================
# (se implementa en serializers y viewsets por separado)

def user_role(request):
    rol = None
    es_admin = False
    es_bibliotecario = False
    if request.user.is_authenticated:
        try:
            perfil = request.user.perfil
            rol = perfil.rol
            es_admin = perfil.es_admin
            es_bibliotecario = perfil.es_bibliotecario
        except Exception:
            if request.user.is_superuser:
                rol = 'admin'
                es_admin = True
                es_bibliotecario = True
    return {
        'user_rol': rol,
        'es_admin': es_admin,
        'es_bibliotecario': es_bibliotecario,
    }

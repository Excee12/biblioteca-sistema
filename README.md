# Sistema de Gestión de Biblioteca

Aplicación web completa desarrollada con **Django** para la Evaluación Sumativa N4 – Programación Back-End (TI3041).

## Descripción

Sistema de administración de biblioteca que permite gestionar libros, autores, categorías, préstamos de libros, usuarios con roles diferenciados, reportes, historial de operaciones y una API RESTful básica.

## Características implementadas (RF01 – RF15)

| RF | Descripción | Estado |
|----|-------------|--------|
| RF01 | Desarrollo con Django + Bootstrap 5 | ✅ |
| RF02 | 6 modelos propios + relaciones (Categoria, Autor, Libro, Prestamo, Historial, PerfilUsuario) | ✅ |
| RF03 | CRUD completo en entidades principales | ✅ |
| RF04 | Validaciones + 2 reglas de negocio (máx. 3 préstamos activos / disponibilidad de ejemplares) | ✅ |
| RF05 | Autenticación y sesiones | ✅ |
| RF06 | 3 roles: Administrador, Bibliotecario, Lector | ✅ |
| RF07 | Gestión de perfil y cambio de contraseña | ✅ |
| RF08 | Dashboard con 4+ indicadores + gráficos (Chart.js) | ✅ |
| RF09 | Búsqueda, filtros y paginación | ✅ |
| RF10 | Gestión de estados de préstamo (5 estados) | ✅ |
| RF11 | Reportes + exportación CSV y PDF | ✅ |
| RF12 | Historial de operaciones | ✅ |
| RF13 | API RESTful (GET + POST) con DRF | ✅ |
| RF14 | Listo para despliegue (Render / PythonAnywhere / VPS) – WhiteNoise incluido | ✅ |
| RF15 | Funcionalidad adicional: Generación de reportes PDF con ReportLab + exportación CSV | ✅ |

## Requisitos

- Python 3.10+
- pip

## Instalación local

```bash
# Clonar o descomprimir el proyecto
cd biblioteca_sistema   # o el nombre de la carpeta donde quedó el proyecto

# Crear entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate   # Linux/Mac
# venv\Scripts\activate    # Windows

# Instalar dependencias
pip install -r requirements.txt

# Migraciones
python manage.py migrate

# Cargar datos de demostración (usuarios, libros, categorías, etc.)
python manage.py cargar_datos

# Ejecutar servidor
python manage.py runserver
```

Abrir http://127.0.0.1:8000

## Usuarios de prueba

| Usuario        | Contraseña  | Rol            |
|----------------|-------------|----------------|
| admin          | admin123    | Administrador  |
| bibliotecario  | biblio123   | Bibliotecario  |
| lector1        | lector123   | Lector         |
| lector2        | lector123   | Lector         |

## API RESTful

Base URL: `/api/`

| Endpoint              | Métodos   | Descripción              |
|-----------------------|-----------|--------------------------|
| `/api/libros/`        | GET, POST | Listar / crear libros    |
| `/api/libros/{id}/`   | GET       | Detalle de libro         |
| `/api/categorias/`    | GET       | Listar categorías        |
| `/api/autores/`       | GET       | Listar autores           |
| `/api/prestamos/`     | GET, POST | Listar / crear préstamos |

Autenticación: Session o Basic Auth.

Ejemplo con curl:

```bash
curl -u admin:admin123 http://127.0.0.1:8000/api/libros/
```

También se puede usar la interfaz browsable de DRF o Postman/Insomnia.

## Estructura del proyecto

```
biblioteca_sistema/
├── core/                   # App principal
│   ├── models.py           # Modelos
│   ├── views.py            # Vistas
│   ├── forms.py            # Formularios
│   ├── api_views.py        # ViewSets API
│   ├── serializers.py      # Serializers DRF
│   ├── urls.py
│   ├── admin.py
│   └── management/commands/cargar_datos.py
├── templates/              # Plantillas HTML
├── static/                 # Archivos estáticos
├── manage.py
├── requirements.txt
└── README.md
```

## Despliegue (ejemplo Render)

1. Crear cuenta en [Render](https://render.com)
2. New → Web Service → conectar repositorio (o subir el código)
3. **Build Command**:
   ```
   pip install -r requirements.txt && python manage.py migrate && python manage.py cargar_datos && python manage.py collectstatic --noinput
   ```
4. **Start Command**:
   ```
   gunicorn biblioteca_sistema.wsgi:application
   ```
5. Variables de entorno recomendadas:
   - `PYTHON_VERSION` = `3.12.0`
   - `SECRET_KEY` = (genera una clave segura)
   - `PRODUCTION` = `1`   (desactiva DEBUG)
   - `ALLOWED_HOSTS` = `.onrender.com` (o tu dominio)

6. WhiteNoise ya está configurado → los archivos estáticos funcionan sin configuración extra.

> **Importante**: Después de desplegar, agrega la URL pública aquí y en la entrega:
> `https://TU-APP.onrender.com`

## Declaración de uso de IA

Este proyecto fue desarrollado con asistencia de herramientas de inteligencia artificial (Grok / xAI) para la generación de código, estructura y documentación, bajo supervisión y revisión del estudiante.

## Autor

Estudiante – Ingeniería Informática - Excequiel Gomez
Sede Curicó – Diciembre 2026

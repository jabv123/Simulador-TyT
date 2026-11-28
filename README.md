# Simulador de Pruebas Saber TyT

Aplicación web en **Django**, **Django REST Framework**, **SimpleJWT**,
**MariaDB**, HTML/CSS/JavaScript vanilla y `openpyxl`.

## Requisitos

- Python 3.11+
- MariaDB (base de datos `utf8mb4`)
- Windows: Visual Studio Build Tools (C++) solo si no existe rueda binaria para
  `mysqlclient`

## Cómo ejecutar la aplicación

### 1. Crear el entorno virtual e instalar dependencias

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Crear la base de datos en MariaDB

```sql
CREATE DATABASE IF NOT EXISTS simulador_tyt
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'simulador_user'@'localhost'
  IDENTIFIED BY 'CAMBIA_ESTA_CLAVE';

GRANT ALL PRIVILEGES ON simulador_tyt.* TO 'simulador_user'@'localhost';
FLUSH PRIVILEGES;
```

### 3. Configurar variables de entorno

```powershell
Copy-Item .env.example .env
```

Edita `.env` con `DJANGO_SECRET_KEY` y las credenciales de MariaDB (`DB_NAME`,
`DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`). No subas `.env` a Git.

### 4. Aplicar migraciones y crear administrador

```powershell
python manage.py migrate
python manage.py createsuperuser
```

Si la base de datos ya contiene las tablas iniciales, respalda MariaDB, verifica
`python manage.py migrate --plan` y ejecuta `python manage.py migrate --fake-initial`.

### 5. Iniciar el servidor

```powershell
python manage.py check
python manage.py runserver
```

Aplicación disponible en `http://127.0.0.1:8000/`.

### Comandos de carga inicial (opcionales)

- `python manage.py seed_admin`: crea el administrador usando `SEED_ADMIN_*` de `.env`.
- `python manage.py seed_practica_tyt`: carga datos ficticios de práctica en base local (acepta `--dry-run`).
- `python manage.py seed_preguntas_demo`: carga preguntas de demostración.

## Pruebas

La suite corre aislada en SQLite en memoria sin modificar MariaDB:

```powershell
python manage.py check --settings=saber_tyt.settings.test
python manage.py makemigrations --check --dry-run --settings=saber_tyt.settings.test
python manage.py test --settings=saber_tyt.settings.test
```

## Módulos y rutas

| App / Carpeta | Rutas principales | Función |
| --- | --- | --- |
| `apps/accounts` | `/api/auth/*`, `/api/usuarios/`, `/api/roles/`, `/api/cursos-academicos/`, `/api/grupos/` | JWT (access 15 min, refresh 1 día con rotación y lista negra), usuarios, roles, permisos y grupos académicos. |
| `apps/questions` | `/api/categorias/`, `/api/preguntas/` | Categorías y preguntas (`MULTIPLE`, `VERDADERO_FALSO`) con desactivación lógica. |
| `apps/quizzes` | `/api/cuestionarios/` | Creación, asignación de preguntas, publicación, cierre y consulta de pruebas disponibles. |
| `apps/attempts` | `/api/cuestionarios/{id}/intentos/iniciar/`, `/api/intentos/`, `/api/resultados/` | Intentos cronometrados, guardado de respuestas y calificación en servidor. |
| `apps/reports` | `/reportes/`, `/reportes/api/`, `/reportes/exportar/` | Reportes (`general`, `periodo`, `curso_grupo`, `estudiante`, `eje`, `dificultad`) y exportación XLSX. |
| `apps/imports` | `/api/importaciones/` | Plantilla, previsualización, confirmación atómica e historial de carga `.xlsx` (máx. 10 MB). |
| `apps/core` | `/`, `/acceso-denegado/`, `/api/configuracion/` | Vistas base y configuración institucional. |
| `templates/` y `static/` | Interfaz web | Plantillas Django y cliente JS vanilla (`api.js`, `auth.js`, `components.js`, `app.js`, `reportes.js`). |

## Reglas del dominio

- **Autorización:** permisos granulares `MODULO.ACCION` validados en servidor (`HasModulePermission`) con alcances `TODOS`, `A_SU_CARGO` y `PROPIOS`.
- **Integridad académica:** preguntas con respuestas registradas y cuestionarios con intentos no se editan; categorías, preguntas y cuestionarios usan desactivación lógica.
- **Evaluación:** el tiempo límite efectivo es `min(fecha_inicio + tiempo_limite_minutos, fecha_cierre)`; la nota se calcula en servidor como `(puntaje obtenido / puntaje posible) * calificación máxima` redondeada a 2 decimales.

## Arquitectura y principios SOLID

Mantener separación de capas y principios SOLID en código nuevo o modificado:

- **S (Responsabilidad única):** `models.py` (esquema e invariantes), `selectors.py` (lecturas y filtros), `services.py` (casos de uso, cálculos y transacciones), `serializers.py` (validación y representación), `views.py` (HTTP y permisos, sin lógica de negocio).
- **O (Abierto/Cerrado):** extender reportes, exportadores o importadores mediante clases base, `Protocol` o estrategias en lugar de ampliar bloques `if/elif`.
- **L (Sustitución de Liskov):** las implementaciones respetan los contratos de entrada, salida y excepciones de su abstracción.
- **I (Segregación de interfaces):** contratos pequeños y específicos por responsabilidad.
- **D (Inversión de dependencias):** los servicios dependen de abstracciones para integraciones externas (Excel, almacenamiento, reloj), facilitando inyección y pruebas unitarias.

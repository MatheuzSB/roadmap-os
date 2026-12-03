[English](README.md) | [Português (BR)](README.pt-BR.md) | **Español**

# Roadmap OS

Aplicación web instalable para organizar estudios de desarrollo de software y ciberseguridad. El frontend original se conservó y se integró con un backend Flask que ofrece autenticación, base de datos y almacenamiento privado por usuario.

## Demo en línea

**https://matheuzsb.pythonanywhere.com**

> Este es un entorno de demostración en un plan de alojamiento gratuito, por lo que puede no estar disponible temporalmente. El registro está abierto a cualquier persona: no uses una contraseña real ni datos personales.

## Capturas de pantalla

> La interfaz está actualmente en portugués.

<p>
  <img src="docs/screenshots/login.png" alt="Pantalla de inicio de sesión" width="48%">
  <img src="docs/screenshots/register.png" alt="Pantalla de registro" width="48%">
</p>
<p>
  <img src="docs/screenshots/workspace.png" alt="Espacio de trabajo con rutina diaria y roadmap de 12 meses" width="48%">
  <img src="docs/screenshots/tasks.png" alt="Pantalla de gestión de tareas" width="48%">
</p>

## Funcionalidades

- Roadmap de 12 meses, rutina diaria y seguimiento del progreso.
- Agenda, diario de estudios, notas, proyectos y certificaciones.
- Laboratorio de preguntas, misiones prácticas, metodología de pentest y referencias.
- Registro, inicio y cierre de sesión con sesión protegida.
- Contraseñas almacenadas como hash scrypt (nunca en texto plano).
- Estado del roadmap persistido en SQLite y aislado por cuenta.
- API autenticada para cargar y guardar el estado, protegida contra CSRF.
- Límite de 10 intentos de inicio de sesión por dirección de origen cada 15 minutos, con el identificador de la IP almacenado como hash.
- Exportación e importación de copias de seguridad en JSON.
- Migración automática del progreso antiguo de `localStorage` a la primera cuenta autenticada.
- PWA instalable; el service worker almacena solo íconos públicos y nunca guarda páginas autenticadas ni respuestas de la API.
- Gestión adicional de tareas con autorización por propietario.

## Tecnologías

- **Backend:** Python y Flask 3.
- **Autenticación y sesiones:** Flask-Login, con hash de contraseñas mediante Werkzeug (scrypt).
- **Formularios y protección CSRF:** Flask-WTF (`CSRFProtect`), con email-validator para validar correos electrónicos.
- **Base de datos:** SQLite mediante Flask-SQLAlchemy (SQLAlchemy 2); configurable con `DATABASE_URL`.
- **Frontend:** HTML, CSS y JavaScript, servidos como plantillas y archivos estáticos de Flask.
- **PWA:** web app manifest y service worker.
- **Pruebas:** pytest.
- **Alojamiento:** la demo en línea funciona en PythonAnywhere (WSGI); Gunicorn detrás de un proxy HTTPS está documentado para alojamiento propio.

## Decisiones técnicas

- **Hash de contraseñas con scrypt.** Las contraseñas nunca se guardan en texto plano; solo se almacena el hash.
- **Aislamiento de datos por cuenta.** Cada cuenta tiene su propia fila en `user_states`, identificada por `user_id`, y el progreso de una cuenta nunca se devuelve a otra.
- **Protección CSRF en la API autenticada.** La API de estado solo acepta solicitudes con un token válido.
- **Entrada de la API restringida.** La API acepta solo los campos de estado que usa el roadmap y limita el tamaño de cada actualización.
- **Cookies reforzadas.** Las cookies de sesión y de "recordarme" son `HttpOnly` y `SameSite=Lax`, el indicador `Secure` se controla con `COOKIE_SECURE`, y las sesiones duran 12 horas.
- **Límite de intentos de inicio de sesión con IP en hash.** Los intentos de fuerza bruta se ralentizan y la dirección IP original no se almacena.
- **Service worker que nunca guarda datos privados.** Solo los íconos públicos entran en la caché, de modo que las páginas autenticadas y las respuestas de la API no pueden servirse desde la caché a la persona equivocada.
- **Secretos fuera del código.** `SECRET_KEY` proviene del entorno (la aplicación se niega a iniciar sin ella), `.env` está ignorado por Git y `.env.example` documenta las variables.
- **Copia local para caídas de conexión.** Los cambios hechos sin conexión se guardan en el almacenamiento local del usuario y se sincronizan cuando vuelve la conexión; la base de datos del servidor sigue siendo la fuente principal.

## Requisitos

- Python 3.12 o superior.
- pip y un entorno virtual.
- Un navegador moderno.

## Ejecutar localmente en Linux

Desde la carpeta del proyecto:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

# Genera una clave y guárdala en .env (haz esto solo una vez).
python -c 'import secrets; from pathlib import Path; Path(".env").write_text("SECRET_KEY=" + secrets.token_urlsafe(48) + "\nCOOKIE_SECURE=false\nDATABASE_URL=sqlite:///roadmap.db\n")'

# Carga las variables e inicia la aplicación.
set -a
source .env
set +a
python run.py
```

Abre `http://127.0.0.1:5000`.

La base de datos SQLite se crea automáticamente en `instance/roadmap.db`. Esa carpeta está ignorada por Git porque contiene datos privados de los usuarios.

## Pruebas

Con el entorno virtual activado:

```bash
pytest -q
```

Las pruebas cubren autenticación, hash de contraseñas, CRUD, aislamiento de tareas, aislamiento del estado del roadmap, validación de la API, límite de intentos de inicio de sesión, rutas PWA y protección CSRF.

## Seguridad y despliegue

- No expongas el servidor de desarrollo de Flask directamente a internet.
- En producción, usa Gunicorn detrás de un proxy HTTPS: `gunicorn --bind 127.0.0.1:8000 run:app`.
- Configura una `SECRET_KEY` robusta y exclusiva para cada entorno. Mantén el archivo `.env` fuera de Git y cárgalo en el shell antes de iniciar el proceso.
- Configura `COOKIE_SECURE=true` solo cuando el sitio se sirva por HTTPS.
- Configura `DATABASE_URL` con la base de datos de producción si no usarás SQLite.
- Haz copias de seguridad periódicas de la base de datos y protege los archivos de respaldo.
- No publiques `instance/`, `.env` ni bases de datos en GitHub.
- El service worker no almacena `/workspace`, `/api/state`, `/login` ni ninguna respuesta privada.
- La demo en línea funciona en PythonAnywhere, con `SECRET_KEY` y `COOKIE_SECURE=true` cargados desde un archivo `.env` fuera de Git.

## PWA y modo sin conexión

La aplicación puede instalarse desde el navegador. El service worker mantiene en caché solo los íconos estáticos. El roadmap y la sincronización de datos dependen del servidor y de una sesión autenticada. Si la conexión se pierde con la pantalla ya abierta, los cambios se conservan en el almacenamiento local de ese usuario y se sincronizan cuando vuelva la conexión. No se garantiza que el espacio privado abra sin conexión después de cerrar y recargar el navegador.

## Estructura

```text
app/
  __init__.py
  models.py
  routes.py
  static/
    icon-192.png
    icon-512.png
    manifest.webmanifest
    sw.js
  templates/
    dashboard.html
    edit_task.html
    login.html
    register.html
    roadmap.html
docs/
  screenshots/
tests/
  test_app.py
instance/             # se crea en ejecución; no versionar
run.py
requirements.txt
```

## Datos y privacidad

Cada cuenta tiene su propia fila en `user_states`, identificada por `user_id`. La API acepta solo los campos de estado que usa el roadmap y limita el tamaño de cada actualización. El progreso de una cuenta nunca se devuelve a otra cuenta.

El almacenamiento local se usa como copia temporal por usuario y como apoyo durante una interrupción de la conexión. La base de datos del servidor es la fuente principal cuando está disponible.

## Nota sobre la generación de preguntas

El generador dinámico original dependía de una API disponible solo dentro del entorno de Claude. Esa integración externa no forma parte de esta instalación; las preguntas y los laboratorios ya incluidos siguen disponibles.

## Licencia

Distribuido bajo la [Licencia MIT](LICENSE).

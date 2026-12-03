# KalixIA

Aplicación web **mobile-first** hecha en Python + Django 5+ y SQLite, en español de Chile, para contar calorías con IA (Gemini) o ingreso manual, revisar tu IMC, seguir tu progreso semanal y entrenar con pesas en casa.

---

## Características principales

- **Cuentas privadas por usuario**: registro, inicio y cierre de sesión seguro (`POST` + CSRF).
- **Perfil y cálculos fisiológicos**: IMC y categoría (bajo peso, normal, sobrepeso, obesidad), gasto diario con **Mifflin-St Jeor**, meta calórica según objetivo (con piso de 1.200 kcal mujeres y 1.500 kcal hombres) y meta de proteína (`1,8 g/kg`).
- **Registro de comidas (IA + Manual)**: describe tu plato en porciones chilenas y/o saca una foto desde el celular (`capture="environment"`). Se consulta la API gratuita de Gemini (`generateContent`, JSON estructurado). Si no hay clave o falla la red, la app muestra un mensaje claro y permite ingreso manual.
- **Pantalla Hoy**: anillo protagonista de calorías restantes (cambia a rojo si te pasas), resumen de macros, barra de proteína, IMC actual y lista de comidas editables/borrables.
- **Pantalla Plan**: consejos personalizados según IMC y objetivo, advertencia si tienes bajo peso y marcaste bajar de peso, caminata recomendada si buscas bajar, y rutinas alternadas A/B según tus días y equipo en casa.
- **Pantalla Progreso**: registro de peso diario, historial, cambio acumulado, kilos restantes para la meta y gráfico de barras de los últimos 7 días.

---

## Requisitos

- Python 3.12+
- Dependencias en `requirements.txt` (`Django` y `requests`).

---

## Cómo ejecutar en local

1. **Clonar o abrir el proyecto** y crear un entorno virtual:
   ```bash
   python -m venv .venv
   ```
   Activar en Windows (PowerShell):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   Activar en Linux/macOS:
   ```bash
   source .venv/bin/activate
   ```

2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar variables de entorno**:
   Copia `.env.example` a `.env` y completa `SECRET_KEY` y tu `GEMINI_API_KEY` (obtenida gratis en Google AI Studio).
   ```bash
   cp .env.example .env
   ```

4. **Aplicar migraciones y levantar el servidor**:
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
   Luego abre `http://127.0.0.1:8000` en tu navegador (o en modo móvil desde DevTools).

5. **Ejecutar los tests**:
   ```bash
   python manage.py test
   ```

---

## Despliegue en PythonAnywhere (paso a paso)

1. **Subir el proyecto** a tu cuenta de PythonAnywhere (por ejemplo en `/home/tu_usuario/kalixAI` usando `git clone` o subiendo un `.zip` desde la pestaña *Files*).

2. **Crear el entorno virtual** en una consola Bash de PythonAnywhere:
   ```bash
   cd ~/kalixAI
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configurar el archivo `.env`** en `/home/tu_usuario/kalixAI/.env`:
   ```env
   SECRET_KEY=pon-aqui-una-clave-larga-y-aleatoria
   DEBUG=False
   GEMINI_API_KEY=tu_api_key_real_de_google_ai_studio
   GEMINI_MODEL=gemini-2.5-flash
   ```

4. **Migrar la base de datos, recolectar estáticos y crear superusuario**:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   ```

5. **Configurar la Web App en modo manual**:
   - Ve a la pestaña **Web** -> **Add a new web app**.
   - Elige **Manual configuration** y selecciona **Python 3.12**.
   - En **Virtualenv**, ingresa la ruta: `/home/tu_usuario/kalixAI/.venv`.

6. **Mapear archivos estáticos (`/static/`)**:
   - En la sección **Static files** de la pestaña **Web**, agrega:
     - **URL**: `/static/`
     - **Directory**: `/home/tu_usuario/kalixAI/staticfiles`

7. **Editar el archivo WSGI** (enlace *WSGI configuration file* en la pestaña **Web**) con este contenido (reemplazando `tu_usuario`):
   ```python
   import os
   import sys

   path = '/home/tu_usuario/kalixAI'
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ['DJANGO_SETTINGS_MODULE'] = 'kalixia.settings'

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```

8. **Nota importante sobre cuentas gratuitas de PythonAnywhere**:
   Las cuentas gratuitas restringen las conexiones salientes a una lista de sitios permitidos (*allowlist*). Para que el análisis con Gemini funcione, confirma que `generativelanguage.googleapis.com` esté en la lista de sitios permitidos de PythonAnywhere (o usa el ingreso manual si tu plan está restringido).

9. Haz clic en **Reload** en la pestaña **Web** y abre `https://tu_usuario.pythonanywhere.com`.

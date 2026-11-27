# Guía de Despliegue — Stonks (PythonAnywhere + SQLite)

Esta guía permite publicar la plataforma web **Stonks** en la nube usando el plan gratuito de **PythonAnywhere**, manteniendo la base de datos **SQLite (`stonks.db`)** con persistencia real en disco.

---

## 1. Clonar e Instalar en PythonAnywhere

1. Crea una cuenta gratuita **Beginner** en [pythonanywhere.com](https://www.pythonanywhere.com/registration/register/beginner/).
2. Abre una consola **Bash** en tu panel y ejecuta:

```bash
git clone https://github.com/Franz2308/stonks.git
cd stonks
mkvirtualenv --python=/usr/bin/python3.11 stonks-env
pip install -r requirements.txt
```

> **Nota:** Si tu servidor de PythonAnywhere utiliza Python 3.10 en lugar de 3.11, usa `--python=/usr/bin/python3.10`.

---

## 2. Configurar la Web App

Ve a la pestaña **Web** &rarr; **Add a new web app** &rarr; **Manual configuration** &rarr; **Python 3.11** (misma versión usada en el virtualenv).

1. **Code:**
   - **Source code:** `/home/<tu_usuario>/stonks`
   - **Working directory:** `/home/<tu_usuario>/stonks`
2. **Virtualenv:**
   - `/home/<tu_usuario>/.virtualenvs/stonks-env`
3. **WSGI configuration file** (`/var/www/<tu_usuario>_pythonanywhere_com_wsgi.py`):
   Reemplaza todo su contenido por:

   ```python
   import os
   import sys

   path = '/home/<tu_usuario>/stonks'
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ['SECRET_KEY'] = 'stonks_prod_si642_2026'
   os.environ['FLASK_DEBUG'] = '0'

   from wsgi import application
   ```

4. **Static files:**
   - **URL:** `/static/`
   - **Directory:** `/home/<tu_usuario>/stonks/static`

5. Haz clic en **Reload `<tu_usuario>.pythonanywhere.com`** en la parte superior de la pestaña **Web**.

---

## 3. Actualizar el Despliegue tras Nuevos Cambios

En la consola **Bash** de PythonAnywhere:

```bash
cd ~/stonks && git pull origin main
```

Luego presiona **Reload** en la pestaña **Web**.

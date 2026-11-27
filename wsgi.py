# -*- coding: utf-8 -*-
"""
wsgi.py
Punto de entrada WSGI para despliegue en servidores de producción (ej. PythonAnywhere, Gunicorn).
"""

import os
import sys

project_home = os.path.dirname(os.path.abspath(__file__))
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from app import app as application  # noqa: E402, F401

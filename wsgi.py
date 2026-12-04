"""Точка входа для PythonAnywhere (WSGI).

На PythonAnywhere не нужен uvicorn: FastAPI запускается как WSGI-приложение.
Путь к этому файлу указывается в настройках веб-приложения (WSGI configuration file).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app  # noqa: E402

application = app

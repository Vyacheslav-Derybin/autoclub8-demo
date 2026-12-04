"""Точка входа для PythonAnywhere (WSGI).

FastAPI — ASGI-приложение. На WSGI-хостингах оборачиваем его
адаптером a2wsgi. База инициализируется явно при импорте,
потому что под WSGI событие старта ASGI не гарантируется.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import db  # noqa: E402

db.init()

from a2wsgi import ASGIMiddleware  # noqa: E402
from app import app  # noqa: E402

application = ASGIMiddleware(app)

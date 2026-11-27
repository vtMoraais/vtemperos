import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Configurações base compartilhadas entre desenvolvimento e produção."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "chave-padrao-apenas-para-dev-local")
    ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'vtemperos.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Limite máximo de upload por arquivo (5 MB) — evita lotar o disco gratuito
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    # Proteção de Cookies de Sessão
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(Config):
    """Ambiente local (Windows / testes)."""

    DEBUG = True
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Ambiente de produção (PythonAnywhere com HTTPS)."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}
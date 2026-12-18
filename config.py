import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-only-change-me')
    DATABASE_NAME = 'pennywise.sqlite'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    MAX_CONTENT_LENGTH = 64 * 1024

class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True
    DEBUG = False

class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False

import os

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-that-is-at-least-32-characters")
os.environ.setdefault("DATABASE_URL", "mysql+asyncmy://test:test@127.0.0.1:3306/test")
os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:6379/15")

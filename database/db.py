"""
Database Connection & Session Management
Supports SQLite (local file) and PostgreSQL, handling thread-safety and connection pooling.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from contextlib import contextmanager
from config.settings import settings

# Configure SQLite connect_args for multithreaded Streamlit/FastAPI apps
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,
    future=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

Base = declarative_base()

def init_db():
    """Initializes all database tables defined in models."""
    import database.models  # noqa: F401
    Base.metadata.create_all(bind=engine)

def get_db():
    """Generator for transactional database sessions. Used as standard FastAPI dependency."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

@contextmanager
def get_db_context():
    """Context manager for transactional database sessions (used with `with get_db_context() as db:`)."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

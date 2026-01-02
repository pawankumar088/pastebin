"""
Database setup and initialization for Pastebin-Lite application.
"""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, scoped_session
from models import Base
import os

# Get database URL from environment or use default SQLite
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///pastebin.db')

# Create engine with connection pooling for concurrent access
engine = create_engine(
    DATABASE_URL,
    connect_args={'check_same_thread': False} if 'sqlite' in DATABASE_URL else {},
    pool_pre_ping=True  # Verify connections before using
)

# Create session factory with scoped_session for thread safety
SessionLocal = scoped_session(sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
))


def init_db():
    """
    Initialize database by creating all tables.
    Should be called once at application startup.
    """
    Base.metadata.create_all(bind=engine)


def get_db():
    """
    Get database session.
    Use as context manager or call close() after use.
    
    Yields:
        Database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connectivity() -> bool:
    """
    Check if database is accessible.
    
    Returns:
        True if database is accessible, False otherwise
    """
    try:
        # Try to execute a simple query
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


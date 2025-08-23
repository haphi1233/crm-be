from typing import Generator, Callable, Any
from contextlib import contextmanager
from app.core.config import settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.exception_handler import ValidationException

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()


@contextmanager
def db_transaction(session: Session):
    """Database transaction context manager with automatic rollback on error"""
    try:
        yield session
        session.commit()
    except SQLAlchemyError as e:
        session.rollback()
        raise ValidationException(f"Database operation failed: {str(e)}")
    except Exception as e:
        session.rollback()
        raise


def safe_db_operation(session: Session, operation: Callable[[], Any]) -> Any:
    """Execute database operation with automatic exception handling"""
    try:
        result = operation()
        session.commit()
        return result
    except SQLAlchemyError as e:
        session.rollback()
        raise ValidationException(f"Database operation failed: {str(e)}")
    except Exception as e:
        session.rollback()
        raise

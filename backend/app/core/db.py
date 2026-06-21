from sqlmodel import SQLModel, create_engine, Session
from app.core.config import settings

# If using SQLite, we add connect_args to allow multithreading
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, echo=False, connect_args=connect_args)

def init_db():
    """Create database tables if they do not exist."""
    SQLModel.metadata.create_all(engine)

def get_session():
    """Dependency generator to retrieve DB session."""
    with Session(engine) as session:
        yield session

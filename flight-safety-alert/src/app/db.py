"""Database connection and ORM utilities."""

import os
from sqlalchemy import create_engine, Column, String, DateTime, Float, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
from typing import Optional

# Database URL from environment or use default
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+mysqlconnector://flightuser:flightpass@localhost:3306/flight_db"
)

# Create engine with connection pooling
engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Flight(Base):
    """Flight data model."""

    __tablename__ = "flights"

    id = Column(Integer, primary_key=True, index=True)
    flight_id = Column(String(50), index=True, nullable=False)
    timestamp_iso = Column(DateTime, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude_m = Column(Integer, nullable=False)
    speed_m_s = Column(Float, nullable=False)
    heading = Column(Float, nullable=False)
    origin = Column(String(10), nullable=True)
    destination = Column(String(10), nullable=True)

    def __repr__(self):
        return f"<Flight {self.flight_id} at {self.timestamp_iso}>"


def get_db() -> Session:
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)


def health_check() -> bool:
    """Check database connectivity."""
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception as e:
        print(f"Database health check failed: {e}")
        return False

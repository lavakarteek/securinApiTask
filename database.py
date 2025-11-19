from sqlalchemy import create_engine, Column, Integer, String, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.types import TypeDecorator, String as StringType
import json

# Custom JSON Type for SQLite (stores as TEXT)
class JSON(TypeDecorator):
    """Enables JSON storage by encoding/decoding as TEXT/JSON."""
    impl = StringType

    def process_bind_param(self, value, dialect):
        if value is not None:
            return json.dumps(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            return json.loads(value)
        return value

# Configuration
# This specifies the connection to the SQLite file
DATABASE_URL = "sqlite:///./recipes.db"

# Create the engine (connect_args needed for SQLite with FastAPI concurrency)
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

Base = declarative_base()

# Session for database interactions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Recipe Model (Table Schema)
class Recipe(Base):
    """Database model storing all required recipe fields."""
    __tablename__ = "recipes"
    
    id = Column(Integer, primary_key=True, index=True)
    cuisine = Column(String, index=True)
    title = Column(String, index=True)
    description = Column(Text)
    serves = Column(String)
    
    # Numeric fields (will be NULL if NaN)
    rating = Column(Float)
    total_time = Column(Integer)
    prep_time = Column(Integer)
    cook_time = Column(Integer)
    
    # Store the full nutrient object as JSON/TEXT
    nutrients = Column(JSON) 

# Create the Database tables
def init_db():
    Base.metadata.create_all(bind=engine)
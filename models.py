from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import class_mapper
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Time, Float, Text, ForeignKey, JSON, Numeric, Date, \
    TIMESTAMP, UUID, LargeBinary, text as text_sql, Interval
from sqlalchemy.types import Enum
from sqlalchemy.ext.declarative import declarative_base


@as_declarative()
class Base:
    id: int
    __name__: str

    # Auto-generate table name if not provided
    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower()

    # Generic to_dict() method
    def to_dict(self):
        """
        Converts the SQLAlchemy model instance to a dictionary, ensuring UUID fields are converted to strings.
        """
        result = {}
        for column in class_mapper(self.__class__).columns:
            value = getattr(self, column.key)
                # Handle UUID fields
            if isinstance(value, uuid.UUID):
                value = str(value)
            # Handle datetime fields
            elif isinstance(value, datetime):
                value = value.isoformat()  # Convert to ISO 8601 string
            # Handle Decimal fields
            elif isinstance(value, Decimal):
                value = float(value)

            result[column.key] = value
        return result




class Achievements(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_state_id = Column(Integer)
    achievement_id = Column(String)
    name = Column(String)
    description = Column(String, nullable=True)
    condition_type = Column(String)
    condition_threshold = Column(Float)
    bonus_multiplier = Column(Float, nullable=True)
    is_earned = Column(Integer)
    earned_timestamp_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class GameStates(Base):
    __tablename__ = "game_states"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer)
    current_resources = Column(Float)
    total_resources_earned = Column(Float)
    total_clicks = Column(Integer)
    resources_per_click = Column(Float)
    resources_per_second = Column(Float)
    prestige_level = Column(Integer)
    stardust_tokens = Column(Float)
    last_save_timestamp_dt = Column(DateTime, server_default=text_sql("now()"))
    last_active_timestamp_dt = Column(DateTime, server_default=text_sql("now()"))
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Generators(Base):
    __tablename__ = "generators"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_state_id = Column(Integer)
    generator_id = Column(String)
    name = Column(String)
    description = Column(String, nullable=True)
    base_cost = Column(Float)
    base_output = Column(Float)
    quantity_owned = Column(Integer)
    total_output_multiplier = Column(Float)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Upgrades(Base):
    __tablename__ = "upgrades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_state_id = Column(Integer)
    upgrade_id = Column(String)
    name = Column(String)
    description = Column(String, nullable=True)
    cost = Column(Float)
    target_type = Column(String)
    target_generator_id = Column(String, nullable=True)
    multiplier_value = Column(Float)
    unlock_condition = Column(String, nullable=True)
    is_purchased = Column(Integer)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String)
    password = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))



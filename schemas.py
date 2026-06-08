from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Achievements(BaseModel):
    game_state_id: int
    achievement_id: str
    name: str
    description: Optional[str]=None
    condition_type: str
    condition_threshold: float
    bonus_multiplier: Optional[float]=None
    is_earned: int
    earned_timestamp_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadAchievements(BaseModel):
    game_state_id: int
    achievement_id: str
    name: str
    description: Optional[str]=None
    condition_type: str
    condition_threshold: float
    bonus_multiplier: Optional[float]=None
    is_earned: int
    earned_timestamp_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class GameStates(BaseModel):
    user_id: int
    current_resources: float
    total_resources_earned: float
    total_clicks: int
    resources_per_click: float
    resources_per_second: float
    prestige_level: int
    stardust_tokens: float
    last_save_timestamp_dt: Any
    last_active_timestamp_dt: Any
    created_at_dt: Optional[Any]=None


class ReadGameStates(BaseModel):
    user_id: int
    current_resources: float
    total_resources_earned: float
    total_clicks: int
    resources_per_click: float
    resources_per_second: float
    prestige_level: int
    stardust_tokens: float
    last_save_timestamp_dt: Any
    last_active_timestamp_dt: Any
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Generators(BaseModel):
    game_state_id: int
    generator_id: str
    name: str
    description: Optional[str]=None
    base_cost: float
    base_output: float
    quantity_owned: int
    total_output_multiplier: float
    created_at_dt: Optional[Any]=None


class ReadGenerators(BaseModel):
    game_state_id: int
    generator_id: str
    name: str
    description: Optional[str]=None
    base_cost: float
    base_output: float
    quantity_owned: int
    total_output_multiplier: float
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Upgrades(BaseModel):
    game_state_id: int
    upgrade_id: str
    name: str
    description: Optional[str]=None
    cost: float
    target_type: str
    target_generator_id: Optional[str]=None
    multiplier_value: float
    unlock_condition: Optional[str]=None
    is_purchased: int
    created_at_dt: Optional[Any]=None


class ReadUpgrades(BaseModel):
    game_state_id: int
    upgrade_id: str
    name: str
    description: Optional[str]=None
    cost: float
    target_type: str
    target_generator_id: Optional[str]=None
    multiplier_value: float
    unlock_condition: Optional[str]=None
    is_purchased: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGameStates(BaseModel):
    user_id: Union[int, float] = Field(...)
    current_resources: Any = Field(...)
    total_resources_earned: Any = Field(...)
    total_clicks: Union[int, float] = Field(...)
    resources_per_click: Any = Field(...)
    resources_per_second: Any = Field(...)
    prestige_level: Union[int, float] = Field(...)
    stardust_tokens: Any = Field(...)
    last_save_timestamp_dt: str = Field(..., max_length=100)
    last_active_timestamp_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGameStatesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    current_resources: Any = Field(...)
    total_resources_earned: Any = Field(...)
    total_clicks: Union[int, float] = Field(...)
    resources_per_click: Any = Field(...)
    resources_per_second: Any = Field(...)
    prestige_level: Union[int, float] = Field(...)
    stardust_tokens: Any = Field(...)
    last_save_timestamp_dt: str = Field(..., max_length=100)
    last_active_timestamp_dt: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGenerators(BaseModel):
    game_state_id: Union[int, float] = Field(...)
    generator_id: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: Optional[str]=None
    base_cost: Any = Field(...)
    base_output: Any = Field(...)
    quantity_owned: Union[int, float] = Field(...)
    total_output_multiplier: Any = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGeneratorsId(BaseModel):
    id: str = Field(..., max_length=100)
    game_state_id: Union[int, float] = Field(...)
    generator_id: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: Optional[str]=None
    base_cost: Any = Field(...)
    base_output: Any = Field(...)
    quantity_owned: Union[int, float] = Field(...)
    total_output_multiplier: Any = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAchievements(BaseModel):
    game_state_id: Union[int, float] = Field(...)
    achievement_id: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: Optional[str]=None
    condition_type: str = Field(..., max_length=20)
    condition_threshold: Any = Field(...)
    bonus_multiplier: Optional[Any]=None
    is_earned: Union[int, float] = Field(...)
    earned_timestamp_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUpgrades(BaseModel):
    game_state_id: Union[int, float] = Field(...)
    upgrade_id: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: Optional[str]=None
    cost: Any = Field(...)
    target_type: str = Field(..., max_length=20)
    target_generator_id: Optional[str]=None
    multiplier_value: Any = Field(...)
    unlock_condition: Optional[str]=None
    is_purchased: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAchievementsId(BaseModel):
    id: str = Field(..., max_length=100)
    game_state_id: Union[int, float] = Field(...)
    achievement_id: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: Optional[str]=None
    condition_type: str = Field(..., max_length=20)
    condition_threshold: Any = Field(...)
    bonus_multiplier: Optional[Any]=None
    is_earned: Union[int, float] = Field(...)
    earned_timestamp_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUpgradesId(BaseModel):
    id: str = Field(..., max_length=100)
    game_state_id: Union[int, float] = Field(...)
    upgrade_id: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: Optional[str]=None
    cost: Any = Field(...)
    target_type: str = Field(..., max_length=20)
    target_generator_id: Optional[str]=None
    multiplier_value: Any = Field(...)
    unlock_condition: Optional[str]=None
    is_purchased: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGameStatesIdQueryParams(BaseModel):
    """Query parameter validation for get_game_states_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGeneratorsIdQueryParams(BaseModel):
    """Query parameter validation for get_generators_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGameStatesIdQueryParams(BaseModel):
    """Query parameter validation for delete_game_states_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGeneratorsIdQueryParams(BaseModel):
    """Query parameter validation for delete_generators_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAchievementsIdQueryParams(BaseModel):
    """Query parameter validation for get_achievements_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUpgradesIdQueryParams(BaseModel):
    """Query parameter validation for get_upgrades_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAchievementsIdQueryParams(BaseModel):
    """Query parameter validation for delete_achievements_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUpgradesIdQueryParams(BaseModel):
    """Query parameter validation for delete_upgrades_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True

from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_game_states(
    request: Request,
    db: Session,
):

    query = db.query(models.GameStates)

    game_states_all = query.all()
    game_states_all = (
        [new_data.to_dict() for new_data in game_states_all]
        if game_states_all
        else game_states_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_states_all": game_states_all},
    }
    return res


async def get_game_states_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GameStates)
    query = query.filter(and_(models.GameStates.id == id))

    game_states_one = query.first()

    game_states_one = (
        (
            game_states_one.to_dict()
            if hasattr(game_states_one, "to_dict")
            else vars(game_states_one)
        )
        if game_states_one
        else game_states_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_states_one": game_states_one},
    }
    return res


async def post_game_states(
    request: Request,
    db: Session,
    raw_data: schemas.PostGameStates,
):
    user_id: Union[int, float] = raw_data.user_id
    current_resources: float = raw_data.current_resources
    total_resources_earned: float = raw_data.total_resources_earned
    total_clicks: Union[int, float] = raw_data.total_clicks
    resources_per_click: float = raw_data.resources_per_click
    resources_per_second: float = raw_data.resources_per_second
    prestige_level: Union[int, float] = raw_data.prestige_level
    stardust_tokens: float = raw_data.stardust_tokens
    last_save_timestamp_dt: str = convert_to_datetime(raw_data.last_save_timestamp_dt)
    last_active_timestamp_dt: str = convert_to_datetime(
        raw_data.last_active_timestamp_dt
    )
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "total_clicks": total_clicks,
        "created_at_dt": created_at_dt,
        "prestige_level": prestige_level,
        "stardust_tokens": stardust_tokens,
        "current_resources": current_resources,
        "resources_per_click": resources_per_click,
        "resources_per_second": resources_per_second,
        "last_save_timestamp_dt": last_save_timestamp_dt,
        "total_resources_earned": total_resources_earned,
        "last_active_timestamp_dt": last_active_timestamp_dt,
    }
    new_game_states = models.GameStates(**record_to_be_added)
    db.add(new_game_states)
    db.commit()
    db.refresh(new_game_states)
    game_states_inserted_record = new_game_states.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_states_inserted_record": game_states_inserted_record},
    }
    return res


async def get_generators(
    request: Request,
    db: Session,
):

    query = db.query(models.Generators)

    generators_all = query.all()
    generators_all = (
        [new_data.to_dict() for new_data in generators_all]
        if generators_all
        else generators_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generators_all": generators_all},
    }
    return res


async def get_generators_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Generators)
    query = query.filter(and_(models.Generators.id == id))

    generators_one = query.first()

    generators_one = (
        (
            generators_one.to_dict()
            if hasattr(generators_one, "to_dict")
            else vars(generators_one)
        )
        if generators_one
        else generators_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generators_one": generators_one},
    }
    return res


async def put_game_states_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGameStatesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    current_resources: float = raw_data.current_resources
    total_resources_earned: float = raw_data.total_resources_earned
    total_clicks: Union[int, float] = raw_data.total_clicks
    resources_per_click: float = raw_data.resources_per_click
    resources_per_second: float = raw_data.resources_per_second
    prestige_level: Union[int, float] = raw_data.prestige_level
    stardust_tokens: float = raw_data.stardust_tokens
    last_save_timestamp_dt: str = convert_to_datetime(raw_data.last_save_timestamp_dt)
    last_active_timestamp_dt: str = convert_to_datetime(
        raw_data.last_active_timestamp_dt
    )
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.GameStates)
    query = query.filter(and_(models.GameStates.id == id))
    game_states_edited_record = query.first()

    if game_states_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "total_clicks": total_clicks,
            "created_at_dt": created_at_dt,
            "prestige_level": prestige_level,
            "stardust_tokens": stardust_tokens,
            "current_resources": current_resources,
            "resources_per_click": resources_per_click,
            "resources_per_second": resources_per_second,
            "last_save_timestamp_dt": last_save_timestamp_dt,
            "total_resources_earned": total_resources_earned,
            "last_active_timestamp_dt": last_active_timestamp_dt,
        }.items():
            setattr(game_states_edited_record, key, value)

        db.commit()

        db.refresh(game_states_edited_record)

        game_states_edited_record = (
            game_states_edited_record.to_dict()
            if hasattr(game_states_edited_record, "to_dict")
            else vars(game_states_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_states_edited_record": game_states_edited_record},
    }
    return res


async def delete_game_states_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GameStates)
    query = query.filter(and_(models.GameStates.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        game_states_deleted = record_to_delete.to_dict()
    else:
        game_states_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_states_deleted": game_states_deleted},
    }
    return res


async def post_generators(
    request: Request,
    db: Session,
    raw_data: schemas.PostGenerators,
):
    game_state_id: Union[int, float] = raw_data.game_state_id
    generator_id: str = raw_data.generator_id
    name: str = raw_data.name
    description: str = raw_data.description
    base_cost: float = raw_data.base_cost
    base_output: float = raw_data.base_output
    quantity_owned: Union[int, float] = raw_data.quantity_owned
    total_output_multiplier: float = raw_data.total_output_multiplier
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "base_cost": base_cost,
        "base_output": base_output,
        "description": description,
        "generator_id": generator_id,
        "created_at_dt": created_at_dt,
        "game_state_id": game_state_id,
        "quantity_owned": quantity_owned,
        "total_output_multiplier": total_output_multiplier,
    }
    new_generators = models.Generators(**record_to_be_added)
    db.add(new_generators)
    db.commit()
    db.refresh(new_generators)
    generators_inserted_record = new_generators.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generators_inserted_record": generators_inserted_record},
    }
    return res


async def put_generators_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGeneratorsId,
):
    id: str = raw_data.id
    game_state_id: Union[int, float] = raw_data.game_state_id
    generator_id: str = raw_data.generator_id
    name: str = raw_data.name
    description: str = raw_data.description
    base_cost: float = raw_data.base_cost
    base_output: float = raw_data.base_output
    quantity_owned: Union[int, float] = raw_data.quantity_owned
    total_output_multiplier: float = raw_data.total_output_multiplier
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Generators)
    query = query.filter(and_(models.Generators.id == id))
    generators_edited_record = query.first()

    if generators_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "base_cost": base_cost,
            "base_output": base_output,
            "description": description,
            "generator_id": generator_id,
            "created_at_dt": created_at_dt,
            "game_state_id": game_state_id,
            "quantity_owned": quantity_owned,
            "total_output_multiplier": total_output_multiplier,
        }.items():
            setattr(generators_edited_record, key, value)

        db.commit()

        db.refresh(generators_edited_record)

        generators_edited_record = (
            generators_edited_record.to_dict()
            if hasattr(generators_edited_record, "to_dict")
            else vars(generators_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generators_edited_record": generators_edited_record},
    }
    return res


async def delete_generators_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Generators)
    query = query.filter(and_(models.Generators.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        generators_deleted = record_to_delete.to_dict()
    else:
        generators_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"generators_deleted": generators_deleted},
    }
    return res


async def get_achievements(
    request: Request,
    db: Session,
):

    query = db.query(models.Achievements)

    achievements_all = query.all()
    achievements_all = (
        [new_data.to_dict() for new_data in achievements_all]
        if achievements_all
        else achievements_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"achievements_all": achievements_all},
    }
    return res


async def get_achievements_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Achievements)
    query = query.filter(and_(models.Achievements.id == id))

    achievements_one = query.first()

    achievements_one = (
        (
            achievements_one.to_dict()
            if hasattr(achievements_one, "to_dict")
            else vars(achievements_one)
        )
        if achievements_one
        else achievements_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"achievements_one": achievements_one},
    }
    return res


async def post_achievements(
    request: Request,
    db: Session,
    raw_data: schemas.PostAchievements,
):
    game_state_id: Union[int, float] = raw_data.game_state_id
    achievement_id: str = raw_data.achievement_id
    name: str = raw_data.name
    description: str = raw_data.description
    condition_type: str = raw_data.condition_type
    condition_threshold: float = raw_data.condition_threshold
    bonus_multiplier: float = raw_data.bonus_multiplier
    is_earned: Union[int, float] = raw_data.is_earned
    earned_timestamp_dt: str = convert_to_datetime(raw_data.earned_timestamp_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "is_earned": is_earned,
        "description": description,
        "created_at_dt": created_at_dt,
        "game_state_id": game_state_id,
        "achievement_id": achievement_id,
        "condition_type": condition_type,
        "bonus_multiplier": bonus_multiplier,
        "condition_threshold": condition_threshold,
        "earned_timestamp_dt": earned_timestamp_dt,
    }
    new_achievements = models.Achievements(**record_to_be_added)
    db.add(new_achievements)
    db.commit()
    db.refresh(new_achievements)
    achievements_inserted_record = new_achievements.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"achievements_inserted_record": achievements_inserted_record},
    }
    return res


async def get_upgrades(
    request: Request,
    db: Session,
):

    query = db.query(models.Upgrades)

    upgrades_all = query.all()
    upgrades_all = (
        [new_data.to_dict() for new_data in upgrades_all]
        if upgrades_all
        else upgrades_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"upgrades_all": upgrades_all},
    }
    return res


async def get_upgrades_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Upgrades)
    query = query.filter(and_(models.Upgrades.id == id))

    upgrades_one = query.first()

    upgrades_one = (
        (
            upgrades_one.to_dict()
            if hasattr(upgrades_one, "to_dict")
            else vars(upgrades_one)
        )
        if upgrades_one
        else upgrades_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"upgrades_one": upgrades_one},
    }
    return res


async def post_upgrades(
    request: Request,
    db: Session,
    raw_data: schemas.PostUpgrades,
):
    game_state_id: Union[int, float] = raw_data.game_state_id
    upgrade_id: str = raw_data.upgrade_id
    name: str = raw_data.name
    description: str = raw_data.description
    cost: float = raw_data.cost
    target_type: str = raw_data.target_type
    target_generator_id: str = raw_data.target_generator_id
    multiplier_value: float = raw_data.multiplier_value
    unlock_condition: str = raw_data.unlock_condition
    is_purchased: Union[int, float] = raw_data.is_purchased
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "cost": cost,
        "name": name,
        "upgrade_id": upgrade_id,
        "description": description,
        "target_type": target_type,
        "is_purchased": is_purchased,
        "created_at_dt": created_at_dt,
        "game_state_id": game_state_id,
        "multiplier_value": multiplier_value,
        "unlock_condition": unlock_condition,
        "target_generator_id": target_generator_id,
    }
    new_upgrades = models.Upgrades(**record_to_be_added)
    db.add(new_upgrades)
    db.commit()
    db.refresh(new_upgrades)
    upgrades_inserted_record = new_upgrades.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"upgrades_inserted_record": upgrades_inserted_record},
    }
    return res


async def put_achievements_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAchievementsId,
):
    id: str = raw_data.id
    game_state_id: Union[int, float] = raw_data.game_state_id
    achievement_id: str = raw_data.achievement_id
    name: str = raw_data.name
    description: str = raw_data.description
    condition_type: str = raw_data.condition_type
    condition_threshold: float = raw_data.condition_threshold
    bonus_multiplier: float = raw_data.bonus_multiplier
    is_earned: Union[int, float] = raw_data.is_earned
    earned_timestamp_dt: str = convert_to_datetime(raw_data.earned_timestamp_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Achievements)
    query = query.filter(and_(models.Achievements.id == id))
    achievements_edited_record = query.first()

    if achievements_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "is_earned": is_earned,
            "description": description,
            "created_at_dt": created_at_dt,
            "game_state_id": game_state_id,
            "achievement_id": achievement_id,
            "condition_type": condition_type,
            "bonus_multiplier": bonus_multiplier,
            "condition_threshold": condition_threshold,
            "earned_timestamp_dt": earned_timestamp_dt,
        }.items():
            setattr(achievements_edited_record, key, value)

        db.commit()

        db.refresh(achievements_edited_record)

        achievements_edited_record = (
            achievements_edited_record.to_dict()
            if hasattr(achievements_edited_record, "to_dict")
            else vars(achievements_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"achievements_edited_record": achievements_edited_record},
    }
    return res


async def delete_achievements_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Achievements)
    query = query.filter(and_(models.Achievements.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        achievements_deleted = record_to_delete.to_dict()
    else:
        achievements_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"achievements_deleted": achievements_deleted},
    }
    return res


async def put_upgrades_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUpgradesId,
):
    id: str = raw_data.id
    game_state_id: Union[int, float] = raw_data.game_state_id
    upgrade_id: str = raw_data.upgrade_id
    name: str = raw_data.name
    description: str = raw_data.description
    cost: float = raw_data.cost
    target_type: str = raw_data.target_type
    target_generator_id: str = raw_data.target_generator_id
    multiplier_value: float = raw_data.multiplier_value
    unlock_condition: str = raw_data.unlock_condition
    is_purchased: Union[int, float] = raw_data.is_purchased
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Upgrades)
    query = query.filter(and_(models.Upgrades.id == id))
    upgrades_edited_record = query.first()

    if upgrades_edited_record:
        for key, value in {
            "id": id,
            "cost": cost,
            "name": name,
            "upgrade_id": upgrade_id,
            "description": description,
            "target_type": target_type,
            "is_purchased": is_purchased,
            "created_at_dt": created_at_dt,
            "game_state_id": game_state_id,
            "multiplier_value": multiplier_value,
            "unlock_condition": unlock_condition,
            "target_generator_id": target_generator_id,
        }.items():
            setattr(upgrades_edited_record, key, value)

        db.commit()

        db.refresh(upgrades_edited_record)

        upgrades_edited_record = (
            upgrades_edited_record.to_dict()
            if hasattr(upgrades_edited_record, "to_dict")
            else vars(upgrades_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"upgrades_edited_record": upgrades_edited_record},
    }
    return res


async def delete_upgrades_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Upgrades)
    query = query.filter(and_(models.Upgrades.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        upgrades_deleted = record_to_delete.to_dict()
    else:
        upgrades_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"upgrades_deleted": upgrades_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """tdCIRHXgTxWjthJanqaL-uE3Ahp6Vc92qcbQrm73WVU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """tdCIRHXgTxWjthJanqaL-uE3Ahp6Vc92qcbQrm73WVU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJha3NoYW5zaHNzajVAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiZWE3ZDk3NDAzOWVlNGI4OWJlNDdkOTQ0ZTAxOWQ5MzciLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiQWtzaGFuc2hHdXNhaW4iLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODE1MDU2NzcsICJleHBpcnlfdGltZSI6IDE3ODE1MDU2Nzd9bTur-j75_zqdEtI-kl4-uJJMAHTz67eClLPpnvheX-6-OxuOSjA-jeacQWH9y227CLZLNt6sGaAhC-B053mcAw",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api-release.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_5b1099bb3d8c4bf6b6f2e1412a9da690",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """tdCIRHXgTxWjthJanqaL-uE3Ahp6Vc92qcbQrm73WVU=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res

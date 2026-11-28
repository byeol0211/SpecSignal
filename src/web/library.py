"""Account-owned bookmarks and personal calendar entries."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints, model_validator

from src.db.connection import user_transaction
from src.web.auth import AuthUser, current_user

router = APIRouter(prefix="/api/account", tags=["account library"])
Account = Annotated[AuthUser, Depends(current_user)]
ItemId = Annotated[str, StringConstraints(pattern=r"^(cert-[0-9]{1,16}|contest-[0-9a-f-]{1,64})$")]
EVENT_COLUMNS = """id, title, start_date as date, end_date as "endDate",
    case event_type when 'exam' then 'cert' when 'contest' then 'comp' when 'school' then 'school' else 'personal' end as type"""
PERSONAL_SCOPE = "user_id=%s and source_type='manual' and event_type in ('exam','contest','personal','school')"
EVENT_TYPES = {"cert": "exam", "comp": "contest", "personal": "personal", "school": "school"}


class Bookmark(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class Event(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    date: date
    end_date: date
    type: Literal["cert", "comp", "personal", "school"]

    @model_validator(mode="after")
    def validate_order(self):
        if self.end_date < self.date:
            raise ValueError("종료일은 시작일보다 빠를 수 없습니다.")
        return self


class NewEvent(Event):
    id: UUID


@router.get("/library")
def library(user: Account):
    with user_transaction(user.claims) as conn:
        bookmarks = conn.execute(
            "select item_id as id, title from public.catalog_bookmarks where user_id=%s order by created_at",
            (user.id,),
        ).fetchall()
        events = conn.execute(
            f"select {EVENT_COLUMNS} from public.calendar_events where {PERSONAL_SCOPE} order by start_date,id",
            (user.id,),
        ).fetchall()
    return {"bookmarks": bookmarks, "events": events}


@router.put("/bookmarks/{item_id}")
def save_bookmark(item_id: ItemId, body: Bookmark, user: Account):
    with user_transaction(user.claims) as conn:
        conn.execute(
            """insert into public.catalog_bookmarks (user_id,item_id,title) values (%s,%s,%s)
               on conflict (user_id,item_id) do update set title=excluded.title""",
            (user.id, item_id, body.title),
        )
    return {"id": item_id, "title": body.title}


@router.delete("/bookmarks/{item_id}")
def remove_bookmark(item_id: ItemId, user: Account):
    with user_transaction(user.claims) as conn:
        conn.execute("delete from public.catalog_bookmarks where user_id=%s and item_id=%s", (user.id, item_id))
    return {"ok": True}


@router.post("/events", status_code=201)
def create_event(body: NewEvent, user: Account):
    with user_transaction(user.claims) as conn:
        row = conn.execute(
            f"""insert into public.calendar_events (id,user_id,title,event_type,start_date,end_date,reminder_enabled)
                values (%s,%s,%s,%s,%s,%s,false) on conflict (id) do nothing returning {EVENT_COLUMNS}""",
            (body.id, user.id, body.title, EVENT_TYPES[body.type], body.date, body.end_date),
        ).fetchone()
        if row is None:
            row = conn.execute(
                f"select {EVENT_COLUMNS} from public.calendar_events where {PERSONAL_SCOPE} and id=%s",
                (user.id, body.id),
            ).fetchone()
        if row is None:
            raise HTTPException(409, "일정 식별자가 이미 사용 중입니다.")
    return row


@router.put("/events/{event_id}")
def update_event(event_id: UUID, body: Event, user: Account):
    with user_transaction(user.claims) as conn:
        row = conn.execute(
            f"""update public.calendar_events set title=%s,event_type=%s,start_date=%s,end_date=%s
                where {PERSONAL_SCOPE} and id=%s returning {EVENT_COLUMNS}""",
            (body.title, EVENT_TYPES[body.type], body.date, body.end_date, user.id, event_id),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "일정을 찾을 수 없습니다.")
    return row


@router.delete("/events/{event_id}")
def remove_event(event_id: UUID, user: Account):
    with user_transaction(user.claims) as conn:
        conn.execute(
            f"delete from public.calendar_events where {PERSONAL_SCOPE} and id=%s",
            (user.id, event_id),
        )
    return {"ok": True}

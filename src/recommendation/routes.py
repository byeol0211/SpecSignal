from collections import OrderedDict
from contextlib import contextmanager
from datetime import date
from threading import Lock
from time import monotonic
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from src.db.connection import user_transaction, service_transaction
from src.web.auth import AuthUser, current_user
from src.recommendation.service import recommend, RecommendationError
from src.recommendation import conversations

router=APIRouter()
_requests=OrderedDict();_lock=Lock();_active=set()

class HistoryMessage(BaseModel):
    role:Literal['user','assistant']
    content:str=Field(min_length=1,max_length=4000)

class LocalEvent(BaseModel):
    title:str=Field(min_length=1,max_length=200)
    start_date:date
    end_date:date|None=None

class RecommendationRequest(BaseModel):
    question:str=Field(min_length=1,max_length=1500)
    target:Literal['all','cert','comp']='all'
    history:list[HistoryMessage]=Field(default_factory=list,max_length=8)
    personal_events:list[LocalEvent]=Field(default_factory=list,max_length=100)
    conversation_id: UUID | None = None

@contextmanager
def request_slot(user_id):
    with _lock:
        now=monotonic()
        if user_id in _active or now-_requests.get(user_id,-100)<8:raise HTTPException(429,'추천을 처리 중이거나 요청이 너무 빠릅니다. 잠시 후 다시 보내주세요.')
        _active.add(user_id);_requests[user_id]=now;_requests.move_to_end(user_id)
        while len(_requests)>4096:_requests.popitem(last=False)
    try:yield
    finally:
        with _lock:_active.discard(user_id)

@router.post('/api/ai/recommend')
def ai_recommend(body:RecommendationRequest,user:AuthUser=Depends(current_user)):
    if not body.question.strip():raise HTTPException(400,'질문을 입력해 주세요.')
    with request_slot(user.id):
        conversation_id, conversation = conversations.read(body.conversation_id, user.id)
        with user_transaction(user.claims) as conn:
            profile=conn.execute('select major,interest_jobs,interest_fields from public.profiles where id=%s',(user.id,)).fetchone()
            prefs=conn.execute('select daily_study_hours,study_period_basis from public.user_preferences where user_id=%s',(user.id,)).fetchone()
            calendar=conn.execute("""select title,start_date,end_date,event_type from public.calendar_events
                where user_id=%s and coalesce(end_date,start_date)>=(now() at time zone 'Asia/Seoul')::date order by start_date limit 200""",(user.id,)).fetchall()
        if not profile or not profile['major']:raise HTTPException(409,'먼저 프로필에 학과를 저장해 주세요.')
        warnings=[];contests=[]
        if body.target!='cert':
            try:
                with service_transaction() as conn:
                    contests=conn.execute("""select id,title,categories,organizer,status,source_url,start_date,end_date,description,eligibility
                        from public.contests where end_date is null or end_date>=(now() at time zone 'Asia/Seoul')::date
                        order by end_date asc nulls last,id limit 1000""").fetchall()
            except Exception:warnings.append('공모전 DB를 조회하지 못해 공모전 추천에서 제외했습니다.')
        events=[*calendar,*[e.model_dump() for e in body.personal_events]]
        try:result=recommend(body.question.strip(),body.target,profile,prefs or {},events,contests,[m.model_dump() for m in body.history],conversation=conversation)
        except RecommendationError as exc:raise HTTPException(503,str(exc)) from None
        result['warnings']=[*warnings,*result['warnings']]
        conversations.save(conversation_id, user.id, conversation)
        result['conversation_id'] = conversation_id
        return result

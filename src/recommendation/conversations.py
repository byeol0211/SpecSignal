"""Short-lived, account-bound chat state. No model calls or database schema changes."""
from collections import OrderedDict
from copy import deepcopy
from threading import Lock
from time import monotonic
from uuid import uuid4
from fastapi import HTTPException

TTL_SECONDS = 1800
MAX_CONVERSATIONS = 128
_states = OrderedDict()
_lock = Lock()


def _prune():
    now = monotonic()
    for key in list(_states):
        if _states[key]['expires'] <= now:
            del _states[key]


def read(conversation_id, user_id):
    if conversation_id is None:
        return str(uuid4()), {}
    key = str(conversation_id)
    with _lock:
        _prune()
        entry = _states.get(key)
        if not entry or entry['user_id'] != user_id:
            raise HTTPException(409, '이 대화가 만료되었거나 현재 계정의 대화가 아닙니다. 새 대화를 시작해 주세요.')
        _states.move_to_end(key)
        return key, deepcopy(entry['state'])


def save(conversation_id, user_id, state):
    with _lock:
        _prune()
        existing = _states.get(conversation_id)
        if existing and existing['user_id'] != user_id:
            raise HTTPException(409, '현재 계정의 대화가 아닙니다.')
        _states[conversation_id] = {'user_id': user_id, 'state': deepcopy(state),
                                    'expires': monotonic() + TTL_SECONDS}
        _states.move_to_end(conversation_id)
        while len(_states) > MAX_CONVERSATIONS:
            _states.popitem(last=False)

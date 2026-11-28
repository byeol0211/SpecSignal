"""Verify account library and its migration in a transaction that always rolls back."""

import json
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException

from src.db.connection import connect
from src.web import library
from src.web.auth import AuthUser


def main():
    migration = Path("supabase/migrations/20261128000100_catalog_bookmarks.sql")
    with connect() as conn:
        try:
            if conn.execute("select to_regclass('public.catalog_bookmarks') as table_name").fetchone()["table_name"] is None:
                conn.execute(migration.read_text(encoding="utf-8"))

            @contextmanager
            def account(claims):
                with conn.transaction():
                    conn.execute(
                        "select set_config('request.jwt.claims',%s,true),set_config('request.jwt.claim.sub',%s,true)",
                        (json.dumps(claims), claims["sub"]),
                    )
                    conn.execute("set local role authenticated")
                    try:
                        yield conn
                    finally:
                        if conn.info.transaction_status.name != "INERROR":
                            conn.execute("reset role")

            users = []
            for _ in range(2):
                uid = str(uuid4())
                conn.execute(
                    """insert into auth.users(id,instance_id,aud,role,email,raw_user_meta_data,raw_app_meta_data)
                       values(%s,'00000000-0000-0000-0000-000000000000','authenticated','authenticated',%s,'{}','{}')""",
                    (uid, uid + "@test.invalid"),
                )
                users.append(AuthUser(uid, {"sub": uid, "role": "authenticated", "aud": "authenticated"}))

            owner, visitor = users
            event = library.NewEvent(id=uuid4(), title="Exam", date="2026-12-01", end_date="2026-12-02", type="cert")
            edit = library.Event(title="Updated", date="2026-12-02", end_date="2026-12-03", type="school")
            with patch.object(library, "user_transaction", account):
                library.save_bookmark("cert-1320", library.Bookmark(title="Certification"), owner)
                library.save_bookmark("cert-1320", library.Bookmark(title="Certification"), owner)
                assert library.create_event(event, owner) == library.create_event(event, owner)
                owner_data = library.library(owner)
                assert len(owner_data["events"]) == len(owner_data["bookmarks"]) == 1
                assert library.library(visitor) == {"bookmarks": [], "events": []}
                with account(visitor.claims):
                    assert conn.execute("select count(*) as n from public.catalog_bookmarks").fetchone()["n"] == 0
                try:
                    library.update_event(event.id, edit, visitor)
                except HTTPException as error:
                    assert error.status_code == 404
                else:
                    raise AssertionError("A different account updated the event")
                library.remove_event(event.id, visitor)
                assert library.update_event(event.id, edit, owner)["type"] == "school"
                library.remove_event(event.id, owner)
                library.remove_bookmark("cert-1320", owner)
                assert library.library(owner) == {"bookmarks": [], "events": []}
            print("PASS: bookmark restore, idempotent writes, event CRUD, two-account isolation")
        finally:
            conn.rollback()
            print("Verification data and any test migration rolled back.")


if __name__ == "__main__":
    main()

"""Local operator entry point: one reviewed character or page edit per call.

No scheduler, HTTP route, default client, automatic retry or automatic refund.
A trusted operator must independently confirm current processing conditions.
"""
from typing import Any, Callable
import os
import time
import secure_main as db
from private_book_review import next_book_review_step
from private_character_sheet_store import _transaction, _id, CharacterSheetUnavailable

def run_one_book_review_step(owner: str, book_id: str, style: str, hero_mode: str, *,
                             client: Any, transfer_permission: Callable[[], bool],
                             source_moderator: Callable[[bytes], bool],
                             prompt_moderator: Callable[[str], bool],
                             image_moderator: Callable[[bytes], bool]) -> dict:
    """Execute at most one explicitly selected step; do not loop on failure."""
    if (os.getenv("APP_ENV", "").lower() != "development"
            or os.getenv("ENABLE_PERSONAL_BOOK_STEP_RUNNER", "").lower() != "true"):
        raise CharacterSheetUnavailable("Local book step runner disabled")
    if client is None or not all(callable(fn) for fn in (
            transfer_permission, source_moderator, prompt_moderator, image_moderator)):
        raise ValueError("Explicit client and independent checks required")
    book_id = _id(book_id)
    before = next_book_review_step(owner, book_id, style, hero_mode)
    state = before["state"]
    if state not in ("prepare_character", "prepare_page"):
        return {"state": state, "processed_page": None, "provider_invoked": False}
    if transfer_permission() is not True:
        raise PermissionError("Current transfer approval required")
    page = before["next_page"]
    with _transaction(owner) as c:
        row = db.sql(c, "SELECT id FROM photo_illustration_requests "
                     "WHERE owner_id=? AND book_id=? AND style=? AND hero_mode=? "
                     "AND page_number=? AND status='pending_review' AND expires_at>?",
                     (owner, book_id, style, hero_mode, page, int(time.time()))).fetchone()
        if not row:
            raise CharacterSheetUnavailable("Selected request unavailable")
        rid = row[0]
    # Preflight is advisory; workers recheck consent, asset integrity and
    # reserve atomically before any provider call. No outer retry is allowed.
    if next_book_review_step(owner, book_id, style, hero_mode) != before:
        raise CharacterSheetUnavailable("Review state changed; inspect again")
    kwargs = dict(client=client, transfer_permission=transfer_permission,
                  source_moderator=source_moderator, prompt_moderator=prompt_moderator,
                  image_moderator=image_moderator)
    if state == "prepare_character":
        from private_character_sheet_worker import process_character_sheet_request
        outcome = process_character_sheet_request(owner, rid, **kwargs)
    else:
        from private_character_page_worker import process_character_page_request
        outcome = process_character_page_request(owner, rid, **kwargs)
    return {"state": "character_ready" if state == "prepare_character" else "page_ready",
            "processed_page": None if state == "prepare_character" else page,
            "provider_invoked": outcome["provider_invoked"]}

"""Synthetic provider only; no network or real photos."""
import pytest
from test_private_character_sheet_store import fixture
from test_private_character_sheet_worker import worker_context

def test_step_runner_is_disabled_by_default(worker_context, monkeypatch):
    (db, store, owner, _, source, _, _), _, images, kwargs = worker_context
    from private_book_step_runner import run_one_book_review_step
    monkeypatch.delenv("ENABLE_PERSONAL_BOOK_STEP_RUNNER", raising=False)
    with pytest.raises(store.CharacterSheetUnavailable):
        run_one_book_review_step(owner, source, "storybook", "explorer", **kwargs)
    assert not images.calls

def test_one_step_at_a_time(worker_context, monkeypatch):
    (db, _, owner, _, source, _, _), _, images, kwargs = worker_context
    from private_book_review import prepare_book_review
    from private_book_step_runner import run_one_book_review_step
    for flag in ("ENABLE_PERSONAL_BOOK_REVIEW", "ENABLE_PERSONAL_BOOK_STEP_RUNNER",
                 "ENABLE_CHARACTER_PAGE_WORKER"):
        monkeypatch.setenv(flag, "true")
    monkeypatch.setenv("PHOTO_EDIT_DAILY_GLOBAL_MICRO_USD", "3000000")
    monkeypatch.setenv("PHOTO_EDIT_DAILY_PARENT_MICRO_USD", "3000000")
    with db.connection() as c:
        book = db.sql(c, "SELECT book_id FROM photo_illustration_requests WHERE id=?", (source,)).fetchone()[0]
    prepare_book_review(owner, book, "storybook", "explorer")
    def step():
        return run_one_book_review_step(owner, book, "storybook", "explorer", **kwargs)
    assert step() == {"state":"character_ready","processed_page":None,"provider_invoked":True}
    assert len(images.calls) == 1
    assert step() == {"state":"page_ready","processed_page":1,"provider_invoked":True}
    assert len(images.calls) == 2
    assert images.calls[0][0] == "reference.jpg"
    assert images.calls[1][0] == "character-sheet.png"
    assert step()["processed_page"] == 2
    assert len(images.calls) == 3


def test_step_runner_denied_transfer_never_reserves(worker_context, monkeypatch):
    (db, _, owner, _, source, _, _), _, images, kwargs = worker_context
    from private_book_review import prepare_book_review
    from private_book_step_runner import run_one_book_review_step

    for flag in ("ENABLE_PERSONAL_BOOK_REVIEW", "ENABLE_PERSONAL_BOOK_STEP_RUNNER",
                 "ENABLE_CHARACTER_PAGE_WORKER"):
        monkeypatch.setenv(flag, "true")
    monkeypatch.setenv("PHOTO_EDIT_DAILY_GLOBAL_MICRO_USD", "3000000")
    monkeypatch.setenv("PHOTO_EDIT_DAILY_PARENT_MICRO_USD", "3000000")
    with db.connection() as c:
        book = db.sql(c, "SELECT book_id FROM photo_illustration_requests WHERE id=?",
                      (source,)).fetchone()[0]
    prepare_book_review(owner, book, "storybook", "explorer")
    kwargs["transfer_permission"] = lambda: False
    with pytest.raises(PermissionError):
        run_one_book_review_step(owner, book, "storybook", "explorer", **kwargs)
    assert not images.calls
    with db.connection() as c:
        for table in ("photo_sheet_attempts", "photo_ai_attempt_reservations", "photo_ai_daily_budget"):
            assert db.sql(c, "SELECT COUNT(*) FROM " + table).fetchone()[0] == 0

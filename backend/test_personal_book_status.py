import pytest
from fastapi import HTTPException
from test_private_character_sheet_store import fixture
from test_private_character_sheet_worker import worker_context
from test_private_character_page_worker import page_context
from test_private_character_reader import reader_context

def test_status_is_owner_only_and_off_by_default(reader_context, monkeypatch):
    (db, _, owner, other, _, page, _), worker, images, kwargs, book = reader_context
    monkeypatch.delenv("ENABLE_PERSONAL_BOOK_STATUS", raising=False)
    with pytest.raises(HTTPException) as error:
        db.private_personal_book_readiness(book, "storybook", "explorer", owner)
    assert error.value.status_code == 404
    monkeypatch.setenv("ENABLE_PERSONAL_BOOK_STATUS", "true")
    report = db.private_personal_book_readiness(book, "storybook", "explorer", owner)
    assert report["total_pages"] == 8 and report["counts"]["ready"] == 0
    assert report["generation_started"] is False
    with pytest.raises(HTTPException) as error:
        db.private_personal_book_readiness(book, "storybook", "explorer", other)
    assert error.value.status_code == 404
    assert len(images.calls) == 1
    worker.process_character_page_request(owner, page, **kwargs)
    assert db.private_personal_book_readiness(book, "storybook", "explorer", owner)["counts"]["ready"] == 1
    db.delete_photo_reference(owner)
    with pytest.raises(HTTPException) as error:
        db.private_personal_book_readiness(book, "storybook", "explorer", owner)
    assert error.value.status_code == 404
    assert len(images.calls) == 2

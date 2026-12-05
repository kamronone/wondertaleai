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
    db.delete_photo_reference(owner, authorization="Bearer " + db.make_token(owner))
    with pytest.raises(HTTPException) as error:
        db.private_personal_book_readiness(book, "storybook", "explorer", owner)
    assert error.value.status_code == 404
    assert len(images.calls) == 2


def test_readiness_http_auth_cache_and_reference_integrity(reader_context, monkeypatch):
    from fastapi.testclient import TestClient

    (db, _, owner, other, _, _, _), _, images, _, book = reader_context
    monkeypatch.setenv("ENABLE_PERSONAL_BOOK_STATUS", "true")
    owner_headers = {"Authorization": "Bearer " + db.make_token(owner)}
    other_headers = {"Authorization": "Bearer " + db.make_token(other)}
    path = f"/api/photos/books/{book}/readiness?style=storybook&hero_mode=explorer"
    with TestClient(db.app) as client:
        assert client.get(path).status_code == 401
        assert client.get(path, headers=other_headers).status_code == 404
        response = client.get(path, headers=owner_headers)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        assert response.json()["generation_started"] is False
        assert response.json()["counts"]["ready"] == 0
        with db.connection() as c:
            db.sql(c, "UPDATE photo_reference_temp SET sha256=? WHERE owner_id=?",
                   ("0" * 64, owner))
            c.commit()
        assert client.get(path, headers=owner_headers).status_code == 404
        # Parent revocation remains possible even when reference integrity fails.
        assert client.delete("/api/photos/reference", headers=owner_headers).status_code == 204
        assert client.get(path, headers=owner_headers).status_code == 404
    assert len(images.calls) == 1

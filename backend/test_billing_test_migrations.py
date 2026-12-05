from pathlib import Path
import pytest
from billing_test_migrations import BILLING_MIGRATIONS, load_billing_migrations


def fixture_files(directory):
    for name in BILLING_MIGRATIONS:
        (directory / name).write_text("-- synthetic fixture\nBEGIN;\nSELECT 1;\nCOMMIT;\n", encoding="utf-8")
    (directory / "001_private_foundation.sql").write_text("DO NOT EXECUTE", encoding="utf-8")
    (directory / "008_private_illustration_assets.sql").write_text("DO NOT EXECUTE", encoding="utf-8")


def test_exact_order_and_private_files_excluded(tmp_path):
    fixture_files(tmp_path)
    result = load_billing_migrations(tmp_path)
    assert tuple(name for name, _ in result) == BILLING_MIGRATIONS
    assert len(result) == 8
    assert all(body == "SELECT 1;" for _, body in result)


def test_missing_required_file_fails(tmp_path):
    fixture_files(tmp_path)
    (tmp_path / BILLING_MIGRATIONS[-1]).unlink()
    with pytest.raises(FileNotFoundError):
        load_billing_migrations(tmp_path)


@pytest.mark.parametrize("content", ["SELECT 1;", "BEGIN;\nSELECT 1;\nCOMMIT;\nSELECT 2;", "BEGIN;\nCOMMIT;\nSELECT 1;\nCOMMIT;"])
def test_invalid_envelope_fails(tmp_path, content):
    fixture_files(tmp_path)
    (tmp_path / BILLING_MIGRATIONS[0]).write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_billing_migrations(tmp_path)

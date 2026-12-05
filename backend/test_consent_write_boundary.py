"""Check actual consent model contracts without starting the application."""
import ast
from pathlib import Path

import pytest
from pydantic import BaseModel, Field, ValidationError

SOURCE = ast.parse(Path(__file__).with_name("secure_main.py").read_text(encoding="utf-8"))
MODELS = {node.name: node for node in SOURCE.body if isinstance(node, ast.ClassDef)}
FUNCTIONS = {node.name: node for node in SOURCE.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


@pytest.mark.parametrize("name", ["PhotoConsentRequest", "ExternalPhotoTransferConsentRequest", "IllustrationConsentRequest"])
def test_consent_requires_actual_json_boolean(name):
    scope = {"BaseModel": BaseModel, "Field": Field}
    exec(compile(ast.Module(body=[MODELS[name]], type_ignores=[]), "<consent>", "exec"), scope)
    model = scope[name]
    for value in ["true", "yes", "false", 1, 0, None, []]:
        with pytest.raises(ValidationError):
            model(agreed=value, policy_version="v1")
    assert model(agreed=True, policy_version="v1").agreed is True
    assert model(agreed=False, policy_version="v1").agreed is False
    if name == "ExternalPhotoTransferConsentRequest":
        for value in ["yes", 1, None]:
            with pytest.raises(ValidationError):
                model(agreed=True, policy_version="v1", acknowledged_provider_transfer=value)


@pytest.mark.parametrize("name", ["update_external_photo_transfer_consent", "update_photo_consent",
    "update_illustration_consent", "upload_photo_reference", "delete_photo_reference", "delete_account"])
def test_sensitive_writes_revalidate_session(name):
    fn = FUNCTIONS[name]
    assert any(a.arg == "authorization" for a in fn.args.args)
    transaction = next(node for node in fn.body if isinstance(node, ast.With))
    assert ast.unparse(transaction.body[0].test) == "not lock_active_parent_session(c, sql, IS_PG, owner, sid, int(time.time()))"
    assert ast.unparse(transaction.body[0].body[0].exc) == "HTTPException(401, 'Invalid session')"

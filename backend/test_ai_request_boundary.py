"""Release contract checks without starting the API or a paid provider."""
import ast
from pathlib import Path

import pytest
from pydantic import BaseModel, Field, ValidationError

SOURCE = ast.parse(Path(__file__).with_name("secure_main.py").read_text(encoding="utf-8"))
FUNCTIONS = {node.name: node for node in SOURCE.body if isinstance(node, ast.FunctionDef)}


def test_sequel_requires_boolean_permission():
    node = next(n for n in SOURCE.body if isinstance(n, ast.ClassDef) and n.name == "StorySequelInput")
    scope = {"BaseModel": BaseModel, "Field": Field}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "<sequel>", "exec"), scope)
    model = scope["StorySequelInput"]
    for value in ["true", "yes", 1, 0, None]:
        with pytest.raises(ValidationError):
            model(idea="A fictional adventure", acknowledged_story_transfer=value)
    assert model(idea="A fictional adventure").acknowledged_story_transfer is False
    assert model(idea="A fictional adventure", acknowledged_story_transfer=True).acknowledged_story_transfer is True


@pytest.mark.parametrize("name", ["enqueue_ai_story", "cancel_queued_ai_job"])
def test_queue_mutations_lock_session_before_write(name):
    fn = FUNCTIONS[name]
    assert any(arg.arg == "authorization" for arg in fn.args.args)
    tx = next(n for n in fn.body if isinstance(n, ast.With))
    assert ast.unparse(tx.body[0].test) == "not lock_active_parent_session(c, sql, IS_PG, owner, sid, int(time.time()))"


def test_claim_locks_parent_before_idempotency_insert():
    fn = FUNCTIONS["_generate_personalized_book"]
    claim = next(n for n in fn.body if isinstance(n, ast.If) and ast.unparse(n.test) == "request_key")
    transaction = claim.body[0]
    assert isinstance(transaction, ast.With)
    assert ast.unparse(transaction.body[0].test) == "not lock_parent(c, sql, IS_PG, owner)"
    assert "INSERT INTO ai_idempotency" in ast.unparse(transaction.body[1])


def test_worker_uses_internal_generation_function():
    worker = ast.unparse(FUNCTIONS["process_one_queued_ai_job"])
    assert "result = _generate_personalized_book(story, owner, key)" in worker

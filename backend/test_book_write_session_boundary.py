"""Source contract and real SQLite session helper tests; no app or provider startup."""
import ast
from pathlib import Path

import pytest

MODULE = ast.parse(Path(__file__).with_name("secure_main.py").read_text(encoding="utf-8"))
FUNCTIONS = {node.name: node for node in MODULE.body if isinstance(node, ast.FunctionDef)}


@pytest.mark.parametrize("name", ["create_book", "delete_book", "set_favorite",
                                  "toggle_favorite", "save_reading_progress"])
def test_book_mutation_rechecks_session_before_sql(name):
    fn = FUNCTIONS[name]
    assert any(arg.arg == "authorization" for arg in fn.args.args)
    first = fn.body[0]
    assert isinstance(first, ast.Assign)
    assert ast.unparse(first.value) == "_authenticated_session(authorization)"
    transaction = next(node for node in fn.body if isinstance(node, ast.With))
    guard = transaction.body[0]
    assert isinstance(guard, ast.If)
    assert ast.unparse(guard.test) == "not lock_active_parent_session(c, sql, IS_PG, owner, sid, int(time.time()))"
    assert isinstance(guard.body[0], ast.Raise)
    assert ast.unparse(guard.body[0].exc) == "HTTPException(401, 'Invalid session')"

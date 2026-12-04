"""Regression tests for the source-input contract of ``build_gp_variants.py``."""

import ast
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "build_gp_variants.py"


def _tree() -> ast.Module:
    return ast.parse(SCRIPT.read_text("utf-8"))


def test_each_source_role_keeps_its_own_checksum_entry():
    assignment = next(
        node
        for node in _tree().body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "EXPECTED"
    )
    assert isinstance(assignment.value, ast.Tuple)
    assert len(assignment.value.elts) == 3


def test_source_decoder_accepts_utf8_conversion_and_latin1_original():
    function = next(
        node
        for node in _tree().body
        if isinstance(node, ast.FunctionDef) and node.name == "decode_source"
    )
    namespace = {}
    exec(compile(ast.Module([function], []), str(SCRIPT), "exec"), namespace)
    decode = namespace["decode_source"]
    assert decode("þorn".encode()) == "þorn"
    assert decode("þorn".encode("iso-8859-1")) == "þorn"

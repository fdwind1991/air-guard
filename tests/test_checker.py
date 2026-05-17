from air_guard.core.checker import check_document
from air_guard.core.parser import parse_source


def diagnostics_for(source: str):
    return check_document(parse_source(source, "x.air")).diagnostics


def test_checker_unknown_type_rejected():
    diagnostics = diagnostics_for("module business.v1\nThing(id: Unknown)\n")
    assert any(d.code == "AIR-TYPE-001" for d in diagnostics)


def test_checker_duplicate_type_rejected():
    diagnostics = diagnostics_for("module business.v1\nThing(id: string)\nThing(value: string)\n")
    assert any(d.code == "AIR-TYPE-002" for d in diagnostics)


def test_checker_duplicate_function_rejected():
    source = """
module business.v1
Input(value: string)
do_it(Input input) -> string
  pure
  ensures result != ""
  example ok:
    input.value = "x"
    => result = "x"
do_it(Input input) -> string
  pure
  ensures result != ""
  example ok:
    input.value = "x"
    => result = "x"
"""
    assert any(d.code == "AIR-FN-001" for d in diagnostics_for(source))


def test_checker_effects_examples_ensures_and_pure_rules():
    missing = diagnostics_for("module business.v1\nInput(value: string)\nf(Input input) -> string\n")
    assert {d.code for d in missing} >= {"AIR-EFFECT-001", "AIR-CONTRACT-002", "AIR-EXAMPLE-001"}
    impure = diagnostics_for("""
module business.v1
Input(value: string)
f(Input input) -> string
  pure
  writes:database.item
  ensures result != ""
  example ok:
    input.value = "x"
    => result = "x"
""")
    assert any(d.code == "AIR-EFFECT-002" for d in impure)


def test_checker_invalid_example_and_expectation_rejected():
    source = """
module business.v1
Status = active | blocked
Input(id: uuid, status: Status)
Output(value: decimal)
f(Input input) -> Output
  pure
  ensures result.value >= 0
  example bad:
    input.missing = "x"
    input.id = "not-a-uuid"
    input.status = nope
    => missing = 1
"""
    codes = [d.code for d in diagnostics_for(source)]
    assert "AIR-EXAMPLE-002" in codes
    assert "AIR-EXAMPLE-003" in codes

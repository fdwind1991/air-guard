import pytest

from air_guard.core.diagnostics import DiagnosticError
from air_guard.core.parser import parse_source
from tests.helpers import sample_source


def test_parser_parses_compact_language():
    document = parse_source(sample_source(), "air/contracts.air")
    assert document.module.name == "business.v1"
    assert [decl.name for decl in document.declarations] == [
        "CustomerStatus",
        "Customer",
        "Order",
        "Discount",
        "calculate_discount",
    ]
    function = document.declarations[-1]
    assert len(function.effects) == 1
    assert len(function.requires) == 2
    assert len(function.ensures) == 2
    assert len(function.examples) == 2


def test_parser_supports_single_line_record_and_comments():
    source = """
    // comment
    module business.v1
    Status = draft | active # comment
    Item(id: uuid, status: Status)
    make_item(Item item) -> Item
      pure
      ensures result.status == active
      example ok:
        item.id = "11111111-1111-1111-1111-111111111111"
        item.status = draft
        => status = active
    """
    document = parse_source(source, "x.air")
    assert document.declarations[1].fields[0].name == "id"


def test_parser_reports_line_column_for_bad_syntax():
    with pytest.raises(DiagnosticError) as exc:
        parse_source("module business.v1\n@@@\n", "bad.air")
    diagnostic = exc.value.diagnostics[0]
    assert diagnostic.code == "AIR-PARSE-002"
    assert diagnostic.file == "bad.air"
    assert diagnostic.line == 2

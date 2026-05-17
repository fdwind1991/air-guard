from air_guard.targets.swift.generator import SwiftGenerator
from tests.helpers import sample_graph


def test_swift_generated():
    file = SwiftGenerator().render(sample_graph(), "out")[0]
    assert "struct Customer: Codable" in file.content
    assert "enum CustomerStatus" in file.content

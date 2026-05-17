from air_guard.targets.sql.generator import SqlGenerator
from tests.helpers import sample_graph


def test_sql_generated():
    file = SqlGenerator().render(sample_graph(), "out")[0]
    assert "-- Graph-Hash:" in file.content
    assert "CREATE TABLE IF NOT EXISTS customer" in file.content

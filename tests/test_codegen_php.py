from air_guard.targets.php.generator import PhpGenerator
from tests.helpers import sample_graph


def test_php_generated():
    file = PhpGenerator().render(sample_graph(), "out")[0]
    assert "<?php" in file.content
    assert "final readonly class Customer" in file.content

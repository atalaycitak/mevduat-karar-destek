import pytest

from mevduat import validate
from samples import RATE, TODAY


@pytest.mark.parametrize("rows", [[], [("2026-12-11", -1.0)], [("2026-12-11", 900.0)],
                                  [("2026-12-11", 44.0), ("2026-12-04", 43.0)]])
def test_bad_data_is_an_error(rows):
    assert validate.check(RATE, rows, TODAY)[0]


def test_jump_and_gap_are_warnings():
    errors, warnings = validate.check(RATE, [("2026-11-06", 30.0), ("2026-12-11", 44.0)], TODAY)
    assert not errors and len(warnings) == 2

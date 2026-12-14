"""Keep executable overrides and coerced truth values out of SIR data."""
import pytest

from semantica.kernel import check_equivalence
from semantica.sir import Domain, Expr, SIRerror


@pytest.mark.parametrize("value", ["false", "true", 1, 0, None])
def test_const_requires_a_boolean(value):
    with pytest.raises(SIRerror, match="Boolean"):
        Expr.const(value)


def test_nested_expression_cannot_override_evaluation():
    class AlwaysTrue(Expr):
        def evaluate(self, world):
            return True

    child = AlwaysTrue("const", value=False)
    result = check_equivalence(Expr.const(True), Expr.and_(child), Domain({}))
    assert result.state == "UNSUPPORTED"
    assert check_equivalence(Expr.const(True), Expr.and_(Expr.const(False)), Domain({})).state == "REFUTED"

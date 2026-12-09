"""The holder census adds up: an object two roots reach is charged once, to the first, and a
holder that reaches a module or function is not charged the world behind it.

Defect named: a census that double-charges a shared object, or walks into a function's
globals, names a holder that holds nothing -- the 30 Nov prereg's own failure shape, a holder
sized by an account of the code instead of by measuring it.
"""
import sys

from tools.settlement_ceiling_probe import deep_sizes


def test_a_shared_object_is_charged_once_to_the_first_root():
    big = [float(i) for i in range(10_000)]
    a = {"x": big}
    b = {"y": big}
    (na, sa, _), (nb, sb, _) = deep_sizes([("a", a), ("b", b)])
    assert sa > sys.getsizeof(big)          # a reaches big and its floats
    assert sb < sys.getsizeof(big)          # b's only new object is its own dict shell
    assert sb == sys.getsizeof(b)


def test_a_function_or_module_root_is_not_walked():
    sizes = dict((n, s) for n, s, _ in deep_sizes([("fn", deep_sizes), ("mod", sys)]))
    assert sizes == {"fn": 0, "mod": 0}


def test_the_census_can_charge_a_big_holder_more_than_a_small_one():
    small, big = list(range(10)), list(range(100_000))
    sizes = {n: s for n, s, _ in deep_sizes([("small", small), ("big", big)])}
    assert sizes["big"] > 100 * sizes["small"]

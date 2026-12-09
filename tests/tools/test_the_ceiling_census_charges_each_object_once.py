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


def test_a_dead_weak_proxy_on_the_heap_does_not_end_the_module_census():
    """The first live census died at phase 2b's return: `isinstance` on a dead proxy raises."""
    import gc
    import weakref

    from tools.settlement_ceiling_probe import _module_roots

    class Thing:
        pass

    t = Thing()
    proxy = weakref.proxy(t)
    del t
    gc.collect()
    holder = [proxy]          # a dead proxy, still reachable from the heap
    assert isinstance(_module_roots(), list)
    del holder


def test_a_census_that_raises_is_recorded_and_the_run_goes_on(tmp_path):
    from tools.settlement_ceiling_probe import _census_soft

    rows: list = []

    def boom():
        raise ReferenceError("weakly-referenced object no longer exists")

    _census_soft(rows, "x", boom, spill=tmp_path / "c.json")
    assert rows[0]["error"].startswith("ReferenceError")
    assert (tmp_path / "c.json").exists()

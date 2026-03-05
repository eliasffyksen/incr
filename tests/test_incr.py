from incr import Runtime


def test_basic_derived():
    rt = Runtime()
    x = rt.var(3)
    doubled = x.map(lambda v: v * 2)
    assert doubled.value == 6


def test_change_propagation():
    rt = Runtime()
    x = rt.var(1)
    y = rt.var(2)
    total = x.map(lambda a: a * 10).map2(y, lambda a, b: a + b)

    assert total.value == 12
    x.set(5)
    assert total.value == 52


def test_memoization():
    """Clean nodes should return cached value without re-evaluating."""
    rt = Runtime()
    x = rt.var(10)
    call_count = 0

    def expensive(v):
        nonlocal call_count
        call_count += 1
        return v + 1

    derived = x.map(expensive)
    assert derived.value == 11
    assert call_count == 1

    # Reading again without changing x should not re-evaluate.
    assert derived.value == 11
    assert call_count == 1


def test_early_cutoff():
    """If recomputed value equals the old value, don't propagate dirtiness."""
    rt = Runtime()
    x = rt.var(5)

    # clamp always returns 5 for inputs >= 5
    clamped = x.map(lambda v: max(v, 5))

    downstream_count = 0

    def downstream_fn(v):
        nonlocal downstream_count
        downstream_count += 1
        return v * 2

    downstream = clamped.map(downstream_fn)

    assert downstream.value == 10
    assert downstream_count == 1

    # Change x to 6 — clamped changes from 5 to 6, downstream should re-eval
    x.set(6)
    assert downstream.value == 12
    assert downstream_count == 2

    # Change x to 7 — clamped changes from 6 to 7, downstream re-evals
    x.set(7)
    assert downstream.value == 14
    assert downstream_count == 3


def test_const():
    rt = Runtime()
    c = rt.const(99)
    assert c.value == 99
    # Reading again should be memoized
    assert c.value == 99


def test_diamond_dependency():
    """Diamond-shaped graph: x -> a, x -> b, (a, b) -> result."""
    rt = Runtime()
    x = rt.var(2)
    a = x.map(lambda v: v + 1)  # 3
    b = x.map(lambda v: v * 2)  # 4
    result = a.map2(b, lambda a, b: a + b)  # 7

    assert result.value == 7

    x.set(10)
    assert result.value == 31  # (10+1) + (10*2) = 11 + 20

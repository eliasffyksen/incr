from incr import Incr, Runtime


def test_map():
    rt = Runtime()
    x = rt.var(3)
    result = x.map(lambda v: v * v)
    assert result.value == 9

    x.set(4)
    assert result.value == 16


def test_map2():
    rt = Runtime()
    x = rt.var(10)
    y = rt.var(20)
    result = x.map2(y, lambda a, b: a + b)
    assert result.value == 30

    y.set(5)
    assert result.value == 15


def test_bind_static():
    """bind where the inner Incr doesn't change shape."""
    rt = Runtime()
    x = rt.var(2)
    y = rt.var(100)

    result = x.bind(lambda v: y.map(lambda b: b + v))
    assert result.value == 102

    x.set(3)
    assert result.value == 103


def test_bind_dynamic():
    """bind where the returned Incr changes based on input."""
    rt = Runtime()
    switch = rt.var(True)
    a = rt.var(10)
    b = rt.var(20)

    result = switch.bind(lambda s: a.map(lambda v: v) if s else b.map(lambda v: v))
    assert result.value == 10

    switch.set(False)
    assert result.value == 20

    b.set(99)
    assert result.value == 99


def test_collect():
    rt = Runtime()
    x = rt.var(1)
    y = rt.var(2)
    z = rt.var(3)

    all_vals = Incr.collect([x, y, z])
    assert all_vals.value == [1, 2, 3]

    y.set(20)
    assert all_vals.value == [1, 20, 3]


def test_chained_maps():
    rt = Runtime()
    x = rt.var(2)
    result = x.map(lambda v: v + 1).map(lambda v: v * 2).map(lambda v: v - 1)
    # (2+1)*2 - 1 = 5
    assert result.value == 5

    x.set(10)
    # (10+1)*2 - 1 = 21
    assert result.value == 21


def test_map2_incr_incr():
    """map2 between two Incr nodes (not Vars)."""
    rt = Runtime()
    x = rt.var(3)
    y = rt.var(4)
    a = x.map(lambda v: v * 2)   # 6
    b = y.map(lambda v: v + 10)  # 14
    result = a.map2(b, lambda a, b: a + b)
    assert result.value == 20

    x.set(5)
    assert result.value == 24  # 10 + 14

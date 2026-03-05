from incr import Runtime


def test_var_read():
    rt = Runtime()
    x = rt.var(42)
    assert x.value == 42


def test_var_set():
    rt = Runtime()
    x = rt.var(1)
    x.set(2)
    assert x.value == 2


def test_var_set_same_value_is_noop():
    rt = Runtime()
    x = rt.var(1)
    derived = x.map(lambda v: v * 2)
    assert derived.value == 2

    # Setting to the exact same object should not dirty dependents
    x.set(x.value)
    assert not derived._dirty

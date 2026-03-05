from incr import Runtime


def test_incremental_decorator():
    rt = Runtime()

    @rt.incremental
    def pipeline(a, b):
        return a.map2(b, lambda x, y: x + y).map(lambda v: v ** 2)

    x = rt.var(2)
    y = rt.var(3)

    result = pipeline(x, y)
    assert result.value == 25  # (2+3)^2

    x.set(4)
    assert result.value == 49  # (4+3)^2


def test_incremental_preserves_name():
    rt = Runtime()

    @rt.incremental
    def my_pipeline(a):
        return a.map(lambda v: v)

    assert my_pipeline.__name__ == "my_pipeline"

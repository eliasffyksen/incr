from __future__ import annotations

from typing import Callable, TypeVar

from .incr import Incr
from .var import Var

T = TypeVar("T")
U = TypeVar("U")
V = TypeVar("V")


def _read(node: Incr | Var):
    """Read the current value of a Var or Incr (triggering dependency tracking)."""
    return node.value


def map(source: Incr[T] | Var[T], fn: Callable[[T], U]) -> Incr[U]:
    runtime = source._runtime
    node = Incr(runtime, lambda: fn(_read(source)))
    node._dirty = True
    runtime._register(node)
    return node


def map2(
    a: Incr[T] | Var[T],
    b: Incr[U] | Var[U],
    fn: Callable[[T, U], V],
) -> Incr[V]:
    runtime = a._runtime
    node = Incr(runtime, lambda: fn(_read(a), _read(b)))
    node._dirty = True
    runtime._register(node)
    return node


def bind(
    source: Incr[T] | Var[T],
    fn: Callable[[T], Incr[U]],
) -> Incr[U]:
    """Dynamic dependency (flatmap). The function *fn* receives the current
    value of *source* and returns a new Incr whose value becomes the result.

    When *source* changes, *fn* is called again and the inner Incr may change,
    correctly dropping old dependencies.
    """
    runtime = source._runtime

    def _compute() -> U:
        val = _read(source)
        inner = fn(val)
        return _read(inner)

    node = Incr(runtime, _compute)
    node._dirty = True
    runtime._register(node)
    return node


def collect(nodes: list[Incr | Var]) -> Incr[list]:
    """Combine a list of Incr/Var nodes into an Incr of a list."""
    if not nodes:
        runtime = None
        for n in nodes:
            runtime = n._runtime
            break
    else:
        runtime = nodes[0]._runtime

    node = Incr(runtime, lambda: [_read(n) for n in nodes])
    node._dirty = True
    runtime._register(node)
    return node

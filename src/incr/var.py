from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Generic, TypeVar

from .runtime import _current_observer, _next_id

if TYPE_CHECKING:
    from .incr import Incr
    from .runtime import Runtime

T = TypeVar("T")
U = TypeVar("U")


class Var(Generic[T]):
    """Mutable input cell. Setting a new value marks dependents dirty."""

    def __init__(self, runtime: Runtime, value: T) -> None:
        self._runtime = runtime
        self._id = _next_id()
        self._value = value
        # Set of Incr nodes that depend on this Var (weak refs).
        self._observers: set[int] = set()

    # -- read ----------------------------------------------------------------

    @property
    def value(self) -> T:
        observer = _current_observer.get()
        if observer is not None:
            self._observers.add(observer._id)
            observer._dependencies.add(self._id)
        return self._value

    # -- write ---------------------------------------------------------------

    def set(self, new_value: T) -> None:
        if new_value is self._value:
            return
        self._value = new_value
        self._mark_observers_dirty()

    def _mark_observers_dirty(self) -> None:
        for obs_id in list(self._observers):
            node = self._runtime._nodes.get(obs_id)
            if node is None:
                self._observers.discard(obs_id)
                continue
            node._mark_dirty()

    # -- combinators (convenience proxies) -----------------------------------

    def map(self, fn: Callable[[T], U]) -> Incr[U]:
        from .combinators import map as cmap

        return cmap(self, fn)

    def map2(self, other: Var[U] | Incr[U], fn: Callable[[T, U], object]) -> Incr:
        from .combinators import map2

        return map2(self, other, fn)

    def bind(self, fn: Callable[[T], Incr[U]]) -> Incr[U]:
        from .combinators import bind

        return bind(self, fn)

    def _as_incr(self) -> Incr[T]:
        """Wrap this Var in an Incr that simply reads it."""
        from .incr import Incr as IncrCls

        node = IncrCls(self._runtime, lambda: self.value)
        node._dirty = True
        self._runtime._register(node)
        return node

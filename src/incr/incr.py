from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Generic, TypeVar

from .runtime import _current_observer, _next_id

if TYPE_CHECKING:
    from .runtime import Runtime
    from .var import Var

T = TypeVar("T")
U = TypeVar("U")

_UNSET = object()


class Incr(Generic[T]):
    """Lazy, memoized computation node (thunk)."""

    def __init__(self, runtime: Runtime, fn: Callable[[], T]) -> None:
        self._runtime = runtime
        self._id = _next_id()
        self._fn = fn
        self._cached: T = _UNSET  # type: ignore[assignment]
        self._dirty = True
        # IDs of nodes this node reads from (Var or Incr).
        self._dependencies: set[int] = set()
        # IDs of Incr nodes that read from this node.
        self._observers: set[int] = set()
        # Strong references to dependency nodes to prevent GC (needed for bind).
        self._strong_refs: list = []

    # -- read ----------------------------------------------------------------

    @property
    def value(self) -> T:
        # Register as dependency of the current observer, if any.
        observer = _current_observer.get()
        if observer is not None:
            self._observers.add(observer._id)
            observer._dependencies.add(self._id)
            observer._strong_refs.append(self)

        if not self._dirty and self._cached is not _UNSET:
            return self._cached

        return self._evaluate()

    def _evaluate(self) -> T:
        # Clear old dependency registrations from sources.
        self._unsubscribe()
        self._dependencies.clear()
        self._strong_refs.clear()

        token = _current_observer.set(self)
        try:
            new_value = self._fn()
        finally:
            _current_observer.reset(token)

        old = self._cached
        self._cached = new_value
        self._dirty = False

        # Early cutoff: if value unchanged, skip propagating.
        if old is not _UNSET and new_value == old:
            return new_value

        return new_value

    # -- dirty marking -------------------------------------------------------

    def _mark_dirty(self) -> None:
        if self._dirty:
            return
        self._dirty = True
        for obs_id in list(self._observers):
            node = self._runtime._nodes.get(obs_id)
            if node is None:
                self._observers.discard(obs_id)
                continue
            if isinstance(node, Incr):
                node._mark_dirty()

    # -- internal ------------------------------------------------------------

    def _unsubscribe(self) -> None:
        """Remove self from the observer sets of all current dependencies."""
        for dep_id in self._dependencies:
            dep = self._runtime._nodes.get(dep_id)
            if dep is not None:
                dep._observers.discard(self._id)

    # -- combinators (convenience methods) -----------------------------------

    def map(self, fn: Callable[[T], U]) -> Incr[U]:
        from .combinators import map as cmap

        return cmap(self, fn)

    def map2(self, other: Incr[U] | Var[U], fn: Callable[[T, U], object]) -> Incr:
        from .combinators import map2

        return map2(self, other, fn)

    def bind(self, fn: Callable[[T], Incr[U]]) -> Incr[U]:
        from .combinators import bind

        return bind(self, fn)

    @staticmethod
    def collect(nodes: list[Incr | Var]) -> Incr[list]:
        from .combinators import collect

        return collect(nodes)

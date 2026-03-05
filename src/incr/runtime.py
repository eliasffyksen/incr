from __future__ import annotations

import contextvars
import itertools
import weakref
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from .incr import Incr
    from .var import Var

T = TypeVar("T")

# Context variable tracking the node currently being evaluated.
# When set, any node whose value is read will be recorded as a dependency.
_current_observer: contextvars.ContextVar[Incr | None] = contextvars.ContextVar(
    "_current_observer", default=None
)

_id_counter = itertools.count()


def _next_id() -> int:
    return next(_id_counter)


class Runtime:
    """Owns the incremental computation graph."""

    def __init__(self) -> None:
        # All live nodes, keyed by id. WeakValueDictionary so nodes can be GC'd.
        self._nodes: weakref.WeakValueDictionary[int, Incr | Var] = (
            weakref.WeakValueDictionary()
        )

    # -- factories -----------------------------------------------------------

    def var(self, value: T) -> Var[T]:
        from .var import Var as VarCls

        v = VarCls(self, value)
        self._nodes[v._id] = v
        return v

    def const(self, value: T) -> Incr[T]:
        from .incr import Incr as IncrCls

        node = IncrCls(self, lambda: value)
        node._dirty = True  # needs one eval to populate cache
        self._nodes[node._id] = node
        return node

    # -- decorator -----------------------------------------------------------

    def incremental(self, fn):
        """Decorator: wraps a function that takes and returns Incr values."""
        from functools import wraps

        @wraps(fn)
        def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)

        return wrapper

    # -- internal helpers ----------------------------------------------------

    def _register(self, node: Incr) -> None:
        self._nodes[node._id] = node

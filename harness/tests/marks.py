"""The mark a test class or a test file carries to run beside other tests in the battery.

    suite_mark = parallel_safe      every class of the file, or a whole suite script
    @parallel_safe                  one class
    @parallel_safe(False)           one class of a marked file that runs in order

The claim: each test writes only under its own temporary folder and reads
nothing another test changes. The battery's suite runner reads the attribute
the decorator sets and the file's ``suite_mark`` by this function's name.
"""

from collections.abc import Callable
from typing import TypeVar, overload

T = TypeVar("T", bound=type)


@overload
def parallel_safe(target: bool) -> Callable[[T], T]: ...
@overload
def parallel_safe(target: T) -> T: ...
def parallel_safe(target: T | bool) -> T | Callable[[T], T]:
    """Mark a test class as safe to run beside others, or with False as one that is not."""
    if isinstance(target, bool):

        def mark(cls: T) -> T:
            cls.PARALLEL_SAFE = target  # type: ignore[attr-defined]
            return cls

        return mark
    target.PARALLEL_SAFE = True  # type: ignore[attr-defined]
    return target

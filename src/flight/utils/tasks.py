from collections.abc import Callable
from functools import wraps
from typing import Any, ParamSpec, TypeVar, cast

from celery.app.task import Task
from httpx import HTTPStatusError, TimeoutException

from app import celery


class BaseTaskWithRetry(Task):  # noqa
    autoretry_for = (
        HTTPStatusError,
        TimeoutException,
    )


P = ParamSpec("P")
T = TypeVar("T")


def celery_task_with_retry(
    name: str,
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    def wrapper_task(func: Callable[P, T]) -> Callable[P, T]:
        @celery.task(name=name, base=BaseTaskWithRetry)
        @wraps(func)
        def celery_task(*_: P.args, **kwargs: P.kwargs) -> T:
            meta = cast(dict[str, Any], kwargs.get("meta"))
            webhook = cast(dict[str, Any], kwargs.get("webhook"))
            return func(meta=meta, **webhook)  # type:ignore

        return celery_task

    return wrapper_task

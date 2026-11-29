from celery.app.base import Celery
from celery.app.task import Task
from flask.app import Flask

from flight.celery.settings import BaseCelerySettings


def make_celery(app: Flask) -> Celery:
    class FlaskTask(Task):
        def __call__(self, *args: object, **kwargs: object) -> object:
            with app.app_context():
                return self.run(*args, **kwargs)

    celery = Celery(app.import_name, task_cls=FlaskTask)
    celery.config_from_object(BaseCelerySettings)
    celery.set_default()
    app.extensions["celery"] = celery

    import flight.celery.signals  # noqa: F401

    return celery

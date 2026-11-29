from flight.celery.settings import BaseCelerySettings


def test_celery_acknowledgement_settings_support_sqs_redelivery():
    assert BaseCelerySettings.task_acks_late is True
    assert BaseCelerySettings.task_acks_on_failure is True
    assert BaseCelerySettings.task_acks_on_timeout is False
    assert BaseCelerySettings.task_reject_on_worker_lost is True

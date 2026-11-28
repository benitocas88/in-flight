import os

from flight.settings.base import *  # noqa

DEBUG = True

if aws_ca_bundle := os.getenv("AWS_CA_BUNDLE"):
    from botocore.httpsession import get_cert_path as get_botocore_cert_path  # type: ignore[import-untyped]
    from kombu.asynchronous.aws import connection as kombu_aws_connection

    def _get_sqs_cert_path(verify: bool | str) -> bool | str:
        if isinstance(verify, bool) and verify:
            return aws_ca_bundle or get_botocore_cert_path(verify)
        return verify

    # Kombu's async SQS poller bypasses Botocore's AWS_CA_BUNDLE handling.
    kombu_aws_connection.get_cert_path = _get_sqs_cert_path

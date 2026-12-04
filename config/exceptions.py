import logging

from django.db import IntegrityError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """Return every error in one consistent shape: {"status_code": int, "errors": ...}."""
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {"status_code": response.status_code, "errors": response.data}
        return response

    if isinstance(exc, IntegrityError):
        logger.warning("IntegrityError: %s", exc)
        return Response(
            {"status_code": 400, "errors": {"detail": "Database integrity error (duplicate or invalid reference)."}},
            status=status.HTTP_400_BAD_REQUEST,
        )

    logger.exception("Unhandled exception")
    return Response(
        {"status_code": 500, "errors": {"detail": "Internal server error."}},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )

"""HTTP events. Never serialize bodies, query strings, headers or exception values."""
import json
import logging
import os
import re
import traceback
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

logger = logging.getLogger('servicetrack.http')


class JsonFormatter(logging.Formatter):
    def format(self, record):
        event = {
            'timestamp': datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec='milliseconds'),
            'level': record.levelname,
            'message': record.getMessage(),
            **record.http,
        }
        return json.dumps(event, ensure_ascii=False)


class ConsoleHandler(logging.StreamHandler):
    def format(self, record):
        line = super().format(record)
        # Keep redirected output (e.g. container logs) valid JSON Lines.
        if record.levelno >= logging.ERROR and self.stream.isatty() and 'NO_COLOR' not in os.environ:
            return f'\033[31m{line}\033[0m'
        return line


def safe_url(request):
    # Show the actual REST identifier only when it is numeric. A dynamic
    # path could otherwise contain e.g. a password-reset token.
    match = getattr(request, 'resolver_match', None)
    if re.fullmatch(
        r'/api/(customers|vehicles|orders|items)/[0-9]{1,19}/(history/|transition/|comment/)?',
        request.path,
    ):
        return request.path
    if match and not match.kwargs and not match.args:
        return request.path
    if match:
        return '/' + match.route
    return '/static/…' if request.path.startswith('/static/') else '/[unresolved]'


def fields(request, status):
    return {
        'method': request.method,
        'url': safe_url(request),
        'ip': request.META.get('REMOTE_ADDR'),
        'status': status,
        'request_id': getattr(request, 'request_id', None),
    }


def log_error(request, exc, status, message):
    # Traceback file, line and function are enough to locate the fault.
    # Raw exception text and source lines may expose SQL parameters or secrets.
    frames = traceback.extract_tb(exc.__traceback__)
    detail = fields(request, status)
    detail['exception'] = type(exc).__name__
    detail['stack_trace'] = [
        f'{Path(frame.filename).name}:{frame.lineno} in {frame.name}'
        for frame in frames
    ]
    logger.error(message, extra={'http': detail})


def api_exception_handler(exc, context):
    from rest_framework.views import exception_handler

    response = exception_handler(exc, context)
    if response is not None and (response.status_code == 404 or response.status_code >= 500):
        message = 'API resource not found' if response.status_code == 404 else 'API server error'
        log_error(context['request'], exc, response.status_code, message)
    return response


class RequestLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = uuid4().hex
        response = self.get_response(request)
        logger.info('HTTP request', extra={'http': fields(request, response.status_code)})
        return response


class DjangoErrorHandler(logging.Handler):
    """Log uncaught exceptions without Django's copy of the raw traceback.

    Normal HTTP responses already have a status in the middleware log.
    """

    def emit(self, record):
        request = getattr(record, 'request', None)
        if request is not None and record.exc_info and record.exc_info[1]:
            log_error(request, record.exc_info[1], record.status_code, 'Unhandled request exception')

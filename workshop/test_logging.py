import io
import json
from datetime import datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import DatabaseError
from django.test import TestCase
from rest_framework.test import APIClient

from config.request_log import logger


class RequestLogTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(get_user_model().objects.create_user('log-test'))
        self.buffer = io.StringIO()
        handler = logger.handlers[0]
        previous = handler.setStream(self.buffer)
        self.addCleanup(handler.setStream, previous)

    def events(self):
        return [json.loads(line) for line in self.buffer.getvalue().splitlines()]

    def test_success_and_validation_error_logged_once_each(self):
        self.assertEqual(self.client.get('/api/orders/?search=private').status_code, 200)
        self.assertEqual(self.client.get('/api/orders/?number=invalid').status_code, 400)
        first, second = self.events()
        self.assertEqual((first['status'], second['status']), (200, 400))
        self.assertNotEqual(first['request_id'], second['request_id'])
        for event in (first, second):
            self.assertEqual(event['level'], 'INFO')
            self.assertIsNotNone(datetime.fromisoformat(event['timestamp']).tzinfo)
            self.assertEqual(event['method'], 'GET')
            self.assertEqual(event['url'], '/api/orders/')
        self.assertNotIn('private', self.buffer.getvalue())

    def test_missing_order_logs_safe_trace_and_context(self):
        response = self.client.get(
            '/api/orders/999999/?search=private',
            REMOTE_ADDR='127.0.0.1', HTTP_X_FORWARDED_FOR='192.0.2.7',
            HTTP_AUTHORIZATION='Bearer private',
        )
        self.assertEqual(response.status_code, 404)
        error, info = self.events()
        self.assertEqual(error['level'], 'ERROR')
        self.assertEqual(error['message'], 'API resource not found')
        self.assertEqual(error['status'], 404)
        self.assertEqual(error['url'], '/api/orders/999999/')
        self.assertEqual(error['ip'], '127.0.0.1')
        self.assertTrue(error['stack_trace'])
        self.assertEqual(info['level'], 'INFO')
        self.assertEqual(info['request_id'], error['request_id'])
        self.assertNotIn('private', self.buffer.getvalue())

    def test_database_error_does_not_dump_credentials(self):
        with patch('config.health.connection.cursor', side_effect=DatabaseError('private')):
            self.assertEqual(self.client.get('/healthz/').status_code, 503)
        error, info = self.events()
        self.assertEqual(error['exception'], 'DatabaseError')
        self.assertTrue(error['stack_trace'])
        self.assertEqual(info['status'], 503)
        self.assertNotIn('private', self.buffer.getvalue())

    def test_password_reset_token_is_not_logged(self):
        self.client.get('/accounts/reset/MQ/private/')
        self.assertNotIn('private', self.buffer.getvalue())

    def test_uncaught_exception_omits_raw_error_message(self):
        self.client.raise_request_exception = False
        with patch('workshop.views.is_manager', side_effect=RuntimeError('private')):
            self.assertEqual(self.client.get('/api/session/').status_code, 500)
        error, info = self.events()
        self.assertEqual(error['exception'], 'RuntimeError')
        self.assertTrue(error['stack_trace'])
        self.assertEqual(info['status'], 500)
        self.assertNotIn('private', self.buffer.getvalue())

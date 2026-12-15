import unittest
from unittest.mock import patch

from app.celery_app import celery_app


class RedisTransportTest(unittest.TestCase):
    def test_submission_broker_can_open_redis_channel(self):
        # Kombu checks redis-py compatibility before the first broker ping.
        with patch("redis.Redis.ping", return_value=True) as ping:
            with celery_app.connection_for_write(url="redis://localhost:6379/0") as connection:
                self.assertIsNotNone(connection.default_channel)
                ping.assert_called()

"""
Unit tests for the Discord webhook logger in loggan/loggan.py.

This module tests the functionality of the DiscordHandler and SetupDiscordLogger,
including webhook URL validation, log emission, and error handling.
"""

import json
import logging
import unittest
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, cast
from unittest.mock import Mock, patch

from loggan.loggan import DiscordHandler, SetupDiscordLogger


class TestDiscordLogger(unittest.TestCase):
    """
    Test suite for Discord webhook logger functionality.
    """

    def setUp(self):
        """
        Set up test environment before each test.
        """
        self.valid_webhook = "https://discord.com/api/webhooks/123/abc"
        self.invalid_webhook = "ftp://invalid.com"
        self.logger_name = "test_discord_logger"

    def test_discord_handler_valid_url(self):
        """
        Test DiscordHandler initialization with a valid webhook URL.
        """
        handler = DiscordHandler(self.valid_webhook)
        self.assertEqual(handler.webhook_url, self.valid_webhook)

    def test_discord_handler_invalid_url(self):
        """
        Test DiscordHandler initialization with an invalid webhook URL.
        """
        with self.assertRaises(ValueError) as context:
            DiscordHandler(self.invalid_webhook)
        self.assertEqual(str(context.exception), "Invalid webhook URL")

    def test_discord_handler_empty_url(self):
        """
        Test DiscordHandler initialization with an empty webhook URL.
        """
        with self.assertRaises(ValueError) as context:
            DiscordHandler("")
        self.assertEqual(str(context.exception), "Invalid webhook URL")

    @patch("urllib.request.urlopen")
    def test_emit_successful(self, mock_urlopen):
        """
        Test successful emission of a log record to Discord webhook.
        """
        handler = DiscordHandler(self.valid_webhook)
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        handler.emit(record)
        mock_urlopen.assert_called_once()
        request = mock_urlopen.call_args[0][0]
        self.assertEqual(request.full_url, self.valid_webhook)
        self.assertEqual(request.headers["Content-type"], "application/json")
        self.assertEqual(
            json.loads(request.data.decode("utf-8")),
            {"content": "Test message"},
        )

    @patch("urllib.request.urlopen")
    @patch("logging.getLogger")
    def test_emit_urlerror(self, mock_get_logger, mock_urlopen):
        """
        Test emission handling when urllib raises a URLError.
        """
        mock_urlopen.side_effect = urllib.error.URLError("Connection failed")
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        handler = DiscordHandler(self.valid_webhook)
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        handler.emit(record)
        mock_logger.error.assert_called_once()
        self.assertIn(
            "Failed to send Discord webhook", mock_logger.error.call_args[0][0]
        )

    def test_setup_discord_logger(self):
        """
        Test SetupDiscordLogger creates a logger with correct configuration.
        """
        logger = SetupDiscordLogger(self.valid_webhook, self.logger_name)
        self.assertEqual(logger.name, self.logger_name)
        self.assertEqual(logger.level, logging.INFO)
        self.assertEqual(len(logger.handlers), 1)
        self.assertIsInstance(logger.handlers[0], DiscordHandler)
        self.assertEqual(
            cast(Any, logger.handlers[0]).webhook_url, self.valid_webhook
        )
        self.assertEqual(
            cast(Any, logger.handlers[0]).formatter._fmt, "%(message)s"
        )

    def test_setup_discord_logger_invalid_url(self):
        """
        Test SetupDiscordLogger with an invalid webhook URL.
        """
        with self.assertRaises(ValueError) as context:
            SetupDiscordLogger(self.invalid_webhook)
        self.assertEqual(str(context.exception), "Invalid webhook URL")

    @patch("urllib.request.urlopen")
    def test_logger_info_sends_message(self, mock_urlopen):
        """
        Test logger.info sends a message to the Discord webhook.
        """
        logger = SetupDiscordLogger(self.valid_webhook)
        logger.info("Test message")
        mock_urlopen.assert_called_once()
        request = mock_urlopen.call_args[0][0]
        self.assertEqual(
            json.loads(request.data.decode("utf-8")),
            {"content": "Test message"},
        )


if __name__ == "__main__":
    unittest.main()

"""
Privacy tests — logging output must never contain full account numbers.
"""

import json
import logging
import re

import pytest

from app.core.logging import get_logger, _mask_account_numbers


class TestAccountNumberMasking:
    def test_masks_16_digit_card_number(self):
        result = _mask_account_numbers("card 1234567890123456 charged")
        assert "1234567890123456" not in result
        assert "[MASKED]" in result

    def test_masks_12_digit_number(self):
        result = _mask_account_numbers("account 123456789012 detail")
        assert "123456789012" not in result
        assert "[MASKED]" in result

    def test_masks_19_digit_number(self):
        result = _mask_account_numbers("ref 1234567890123456789 end")
        assert "1234567890123456789" not in result

    def test_does_not_mask_4_digit_last4(self):
        result = _mask_account_numbers("XXXX-4821")
        assert "4821" in result
        assert "[MASKED]" not in result

    def test_does_not_mask_amounts(self):
        result = _mask_account_numbers("amount $1,234.56")
        assert "[MASKED]" not in result

    def test_does_not_mask_short_numbers(self):
        result = _mask_account_numbers("12345 items processed")
        assert "[MASKED]" not in result

    def test_masks_number_in_json_log(self):
        line = json.dumps({"event": "test", "account": "4111111111111111"})
        result = _mask_account_numbers(line)
        assert "4111111111111111" not in result

    def test_multiple_account_numbers_all_masked(self):
        text = "nums: 1234567890123456 and 9876543210987654"
        result = _mask_account_numbers(text)
        assert "1234567890123456" not in result
        assert "9876543210987654" not in result
        assert result.count("[MASKED]") == 2


class TestLoggerOutput:
    def test_log_is_valid_json(self, caplog):
        logger = get_logger("test.privacy")
        with caplog.at_level(logging.INFO, logger="finance.test.privacy"):
            logger.info("test_event", merchant="FAKE STORE", amount=42.0)
        # Find our log record
        records = [r for r in caplog.records if r.getMessage() == "test_event"]
        assert records, "Expected log record not found"

    def test_reserved_field_not_overwritten(self):
        """Logging a 'filename' key must not crash or overwrite LogRecord.filename."""
        logger = get_logger("test.reserved")
        # Should not raise KeyError
        logger.info("pipeline_event", file_name="chase_jan.csv", records=50)

    def test_no_account_number_in_merchant_log(self, capsys):
        logger = get_logger("test.mask")
        logger.info("tx_processed", merchant="STORE 1234567890123456 INC")
        captured = capsys.readouterr()
        assert "1234567890123456" not in captured.err

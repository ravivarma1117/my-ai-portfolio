import json
import unittest

import pandas as pd

from app import analyse, classify_reasons, is_safe_apologetic_message


class FakeGroqText:
    def __init__(self, text):
        self.text = text


class FakeCompletions:
    def __init__(self, text):
        self.text = text

    def create(self, **kwargs):
        message = type("Message", (), {"content": self.text})()
        choice = type("Choice", (), {"message": message})()
        return type("Result", (), {"choices": [choice]})()


class FakeClient:
    def __init__(self, text):
        self.chat = type("Chat", (), {"completions": FakeCompletions(text)})()


class DeliveryDelayTests(unittest.TestCase):
    def test_01_delivered_on_time_has_zero_delay(self):
        df = pd.DataFrame([{
            "order_id": "A", "city": "C", "courier": "R",
            "order_date": "2026-01-01", "promised_date": "2026-01-05",
            "delivered_date": "2026-01-05", "delay_reason": "No delay",
        }])
        self.assertEqual(int(analyse(df).iloc[0]["delay_days"]), 0)

    def test_02_delivered_early_has_zero_delay(self):
        df = pd.DataFrame([{
            "order_id": "A", "city": "C", "courier": "R",
            "order_date": "2026-01-01", "promised_date": "2026-01-05",
            "delivered_date": "2026-01-03", "delay_reason": "No delay",
        }])
        self.assertEqual(int(analyse(df).iloc[0]["delay_days"]), 0)

    def test_03_delivered_late_uses_actual_minus_promised(self):
        df = pd.DataFrame([{
            "order_id": "A", "city": "C", "courier": "R",
            "order_date": "2026-01-01", "promised_date": "2026-01-05",
            "delivered_date": "2026-01-08", "delay_reason": "Traffic",
        }])
        self.assertEqual(int(analyse(df).iloc[0]["delay_days"]), 3)

    def test_04_undelivered_after_promise_uses_reference_date(self):
        df = pd.DataFrame([{
            "order_id": "A", "city": "C", "courier": "R",
            "order_date": "2026-01-01", "promised_date": "2026-01-05",
            "delivered_date": "", "delay_reason": "Traffic",
        }])
        result = analyse(df, reference_date="2026-01-10")
        self.assertEqual(result.iloc[0]["delivery_status"], "Undelivered")
        self.assertEqual(int(result.iloc[0]["delay_days"]), 5)

    def test_05_undelivered_before_promise_has_zero_delay(self):
        df = pd.DataFrame([{
            "order_id": "A", "city": "C", "courier": "R",
            "order_date": "2026-01-01", "promised_date": "2026-01-05",
            "delivered_date": "", "delay_reason": "Traffic",
        }])
        self.assertEqual(int(analyse(df, reference_date="2026-01-03").iloc[0]["delay_days"]), 0)

    def test_06_invalid_promise_has_zero_delay(self):
        df = pd.DataFrame([{
            "order_id": "A", "city": "C", "courier": "R",
            "order_date": "2026-01-01", "promised_date": "not-a-date",
            "delivered_date": "2026-01-08", "delay_reason": "Traffic",
        }])
        self.assertEqual(int(analyse(df, reference_date="2026-01-10").iloc[0]["delay_days"]), 0)

    def test_07_apologetic_message_passes_validation(self):
        self.assertTrue(is_safe_apologetic_message(
            "We're sorry your order is delayed. We appreciate your patience."
        ))

    def test_08_defensive_message_fails_validation(self):
        self.assertFalse(is_safe_apologetic_message(
            "We're sorry, but this is not our fault."
        ))

    def test_09_valid_classification_output_is_parsed(self):
        reasons = ["Traffic congestion", "Weather disruption"]
        payload = {"classifications": [
            {"reason": "Traffic congestion", "bucket": "Traffic / Route"},
            {"reason": "Weather disruption", "bucket": "Weather"},
        ]}
        result = classify_reasons(FakeClient(json.dumps(payload)), reasons, "test-model")
        self.assertEqual(result["Traffic congestion"], "Traffic / Route")

    def test_10_invalid_classification_output_is_rejected(self):
        reasons = ["Traffic congestion"]
        payload = {"classifications": [
            {"reason": "Unknown reason", "bucket": "Other"},
        ]}
        with self.assertRaises(ValueError):
            classify_reasons(FakeClient(json.dumps(payload)), reasons, "test-model")


if __name__ == "__main__":
    unittest.main()

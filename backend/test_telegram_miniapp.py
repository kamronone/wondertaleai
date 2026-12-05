import hashlib
import hmac
import json
import unittest
from urllib.parse import urlencode
from telegram_miniapp import (TelegramValidationError, validate_init_data,
    valid_webhook_secret, quest_deep_link, welcome_message)

TOKEN = "123456:synthetic_test_token"
NOW = 1800000000

def signed(**overrides):
    fields = {"auth_date": str(NOW), "user": json.dumps({"id": 123456789, "first_name": "Test"}),
              "start_param": "q_example", **overrides}
    data = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(key, data.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)

class TelegramBoundaryTest(unittest.TestCase):
    def test_valid(self):
        result = validate_init_data(signed(), TOKEN, now=NOW)
        self.assertEqual(result.user_id, 123456789)
        self.assertEqual(result.start_param, "q_example")
        self.assertEqual(len(result.assertion_hash), 64)

    def test_invalid(self):
        for raw in (signed() + "&user=x", signed() + "&hash=x",
                    signed().replace("q_example", "q_tampered"),
                    signed(auth_date=str(NOW-301)), signed(auth_date=str(NOW+31)),
                    signed(user='{"id":true}'), signed(user='{"id":123,"is_bot":true}'),
                    signed(start_param="private/path"), "", "bad"):
            with self.subTest(raw=raw), self.assertRaises(TelegramValidationError):
                validate_init_data(raw, TOKEN, now=NOW)
        with self.assertRaises(TelegramValidationError):
            validate_init_data(signed(), "wrong", now=NOW)

    def test_ambiguous_canonical_fields(self):
        for raw in (signed(extra="x\nauth_date=1"), signed(extra="x\ry"), signed(**{"bad-key":"x"})):
            with self.assertRaises(TelegramValidationError):
                validate_init_data(raw,TOKEN,now=NOW)

    def test_signature_field(self):
        self.assertEqual(validate_init_data(signed(signature="example"), TOKEN, now=NOW).user_id, 123456789)

    def test_webhook(self):
        secret = "a"*32
        self.assertTrue(valid_webhook_secret(secret, secret))
        for value in (None, "", "b"*32, "☃"):
            self.assertFalse(valid_webhook_secret(value, secret))
        self.assertFalse(valid_webhook_secret("", ""))

    def test_quest(self):
        self.assertEqual(quest_deep_link("WonderTaleTestBot", "a"*22),
                         "https://t.me/WonderTaleTestBot?startapp=q_"+"a"*22)
        with self.assertRaises(ValueError):
            quest_deep_link("WonderTaleTestBot", "book/123")

    def test_welcome(self):
        msg = welcome_message(123, "https://example.org", "ru")
        self.assertEqual(msg["chat_id"], 123)
        self.assertEqual(msg["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"], "https://example.org")
        with self.assertRaises(ValueError):
            welcome_message(-123, "https://example.org")
        with self.assertRaises(ValueError):
            welcome_message(123, "http://example.org")

if __name__ == "__main__":
    unittest.main()

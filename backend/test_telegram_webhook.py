import unittest
from telegram_webhook import start_reply

URL = "https://example.org/"
NAME = "WonderTaleTestBot"

def update(text="/start", lang="ru", kind="private"):
    return {"update_id": 1, "message": {"chat": {"id": 42, "type": kind},
        "from": {"id": 42, "is_bot": False, "language_code": lang}, "text": text}}

class TelegramWebhookTests(unittest.TestCase):
    def test_start(self):
        reply = start_reply(update(), URL, NAME)
        self.assertEqual(reply["method"], "sendMessage")
        self.assertEqual(reply["chat_id"], 42)
        self.assertEqual(reply["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"], URL)

    def test_languages(self):
        self.assertIn("Welcome", start_reply(update(lang="en-US"), URL, NAME)["text"])
        self.assertIn("Ertaklar", start_reply(update(lang="uz"), URL, NAME)["text"])

    def test_only_private_start(self):
        for value in (None, [], {}, update("/help"), update("/start@OtherBot"),
                      update(kind="group"), update(text="hello"), update(text="   ")):
            self.assertEqual(start_reply(value, URL, NAME), {})
        altered = update()
        altered["message"]["from"]["id"] = 43
        self.assertEqual(start_reply(altered, URL, NAME), {})
        altered = update()
        altered["message"]["from"]["is_bot"] = True
        self.assertEqual(start_reply(altered, URL, NAME), {})

    def test_start_payload_is_not_exposed(self):
        reply = start_reply(update("/start private-secret"), URL, NAME)
        self.assertNotIn("private-secret", str(reply))
        self.assertTrue(start_reply(update("/start@WonderTaleTestBot"), URL, NAME))

if __name__ == "__main__":
    unittest.main()

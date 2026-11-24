import contextlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import background
import main
import personality
import voice
from version_info import PRODUCT_NAME


ROOT = Path(__file__).resolve().parents[1]


class BrandingTests(unittest.TestCase):
    def test_product_identity_and_active_personalities_are_kuzco(self):
        self.assertEqual(PRODUCT_NAME, "Kuzco")
        for name in ("default", "kuzco"):
            self.assertIn("Your name is Kuzco", personality.personality_context(name))

    def test_text_conversation_uses_current_product_label(self):
        output = io.StringIO()
        answer = {"content": json.dumps({"answer": "Hello."})}
        with patch("builtins.input", side_effect=["Hello", "/exit"]), \
             contextlib.redirect_stdout(output):
            main.conversation(send=lambda _: answer)
        self.assertIn("Kuzco (default)", output.getvalue())
        self.assertIn("Kuzco: Hello.", output.getvalue())
        self.assertNotIn("Jarvis", output.getvalue())

    def test_voice_conversation_uses_current_product_label(self):
        listener = Mock(); listener.listen.return_value = "Hello"
        output = io.StringIO()
        with patch("builtins.input", side_effect=["", "/exit"]), \
             contextlib.redirect_stdout(output):
            voice.conversation(lambda *args, **kwargs: "Hello.", listener=listener,
                               speaker=Mock())
        self.assertIn("Kuzco voice (default)", output.getvalue())
        self.assertIn("Kuzco: Hello.", output.getvalue())
        self.assertNotIn("Jarvis", output.getvalue())

    def test_background_privacy_parser_accepts_current_and_legacy_prefixes(self):
        logger = Mock(); output = background.EventOutput(logger)
        output.write("Kuzco: CURRENT PRIVATE ANSWER\n[state] IDLE\n")
        output.write("Jarvis: LEGACY PRIVATE ANSWER\n[state] IDLE\n")
        logged = str(logger.info.call_args_list)
        self.assertNotIn("CURRENT PRIVATE", logged)
        self.assertNotIn("LEGACY PRIVATE", logged)
        self.assertEqual(logged.count("Final response ready"), 2)

    def test_confirmed_active_sources_have_no_legacy_user_label(self):
        for path in (ROOT / "main.py", ROOT / "voice.py",
                     ROOT / "personalities/default.txt"):
            with self.subTest(path=path.name):
                self.assertNotIn("Jarvis", path.read_text())


if __name__ == "__main__":
    unittest.main()

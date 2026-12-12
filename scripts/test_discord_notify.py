import unittest
from unittest.mock import patch
import discord_notify as d

ENTRY = {"id":"example", "date":"2026-12-12", "area":"RankedBOT", "type":"Improvement",
         "title":"Example", "summary":"Public summary"}
class DiscordTests(unittest.TestCase):
    def run_mode(self, mode, state):
        return patch.multiple(d, read_state=unittest.mock.DEFAULT, save_state=unittest.mock.DEFAULT,
                              deliver=unittest.mock.DEFAULT, github=unittest.mock.DEFAULT)

    def test_bootstrap_latest_only(self):
        older = dict(ENTRY, id="older", date="2026-12-01")
        with patch.dict(d.os.environ, {"DISCORD_MODE":"bootstrap","GITHUB_SHA":"abc","DISCORD_CHANGELOG_WEBHOOK":"dummy"}), patch("discord_notify.pathlib.Path.read_text", return_value=__import__("json").dumps([ENTRY,older])), self.run_mode("bootstrap", None) as m:
            m["read_state"].return_value=(None,None)
            m["save_state"].return_value="newsha"
            d.main()
            m["deliver"].assert_called_once_with(ENTRY)
            self.assertEqual(m["save_state"].call_args.args[0], {"older":"baseline","example":"sent"})

    def test_payload(self):
        p = d.payload(ENTRY)
        self.assertEqual(p["allowed_mentions"], {"parse":[]})
        self.assertEqual(p["embeds"][0]["color"], 0x3498db)
        self.assertNotIn("id", p["embeds"][0])

    @patch("discord_notify.pathlib.Path.read_text", return_value='[{"id":"example","date":"2026-12-12","area":"RankedBOT","type":"Improvement","title":"Example","summary":"Public summary"}]')
    def test_modes(self, _):
        with patch.dict(d.os.environ, {"DISCORD_MODE":"baseline","GITHUB_SHA":"abc"}), self.run_mode("baseline", None) as m:
            m["read_state"].return_value=(None,None)
            d.main()
            m["save_state"].assert_called_once_with({"example":"baseline"},None)
            m["deliver"].assert_not_called()
        with patch.dict(d.os.environ, {"DISCORD_MODE":"preview"}), self.run_mode("preview", {}) as m:
            m["read_state"].return_value=({},"sha")
            d.main()
            m["deliver"].assert_not_called()
            m["save_state"].assert_not_called()
        with patch.dict(d.os.environ, {"DISCORD_MODE":"publish","DISCORD_CHANGELOG_WEBHOOK":"dummy"}), self.run_mode("publish", {}) as m:
            m["read_state"].return_value=({},"sha")
            m["save_state"].return_value="next"
            d.main()
            m["deliver"].assert_called_once_with(ENTRY)
            self.assertEqual(m["save_state"].call_count,2)
        with patch.dict(d.os.environ, {"DISCORD_MODE":"publish","DISCORD_CHANGELOG_WEBHOOK":"dummy"}), self.run_mode("publish", {}) as m:
            m["read_state"].return_value=({"example":"sent"},"sha")
            d.main()
            m["deliver"].assert_not_called()
        with patch.dict(d.os.environ, {"DISCORD_MODE":"publish","DISCORD_CHANGELOG_WEBHOOK":"dummy"}), self.run_mode("publish", {}) as m:
            m["read_state"].return_value=({"example":"pending"},"sha")
            with self.assertRaises(RuntimeError):
                d.main()
            m["deliver"].assert_not_called()

if __name__ == "__main__":
    unittest.main()

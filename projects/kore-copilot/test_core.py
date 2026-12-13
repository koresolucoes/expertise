import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import core

class CoreTests(unittest.TestCase):
    def test_project_validation(self):
        with self.assertRaises(ValueError):
            core.project_directory(None)
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(core.project_directory(directory), Path(directory).resolve())
            file = Path(directory) / "file"
            file.touch()
            with self.assertRaises(ValueError):
                core.project_directory(file)

    @patch("core.shutil.which", side_effect=lambda name: "/usr/bin/" + name)
    def test_codex_argv_is_not_shell(self, _which):
        with tempfile.TemporaryDirectory(prefix="project ; ") as directory:
            argv = core.codex_command(directory)
            self.assertEqual(argv[3], str(Path(directory).resolve()))
            self.assertIn("read-only", argv)
            self.assertIn("on-request", argv)
            self.assertNotIn("danger-full-access", argv)

    @patch("core.build_opener")
    def test_local_chat_and_payload(self, opener):
        response = MagicMock()
        response.read.return_value = b'{"message":{"content":"OK"}}'
        opener.return_value.open.return_value.__enter__.return_value = response
        self.assertEqual(core.ask_ollama("qwen3:1.7b", [{"role":"user","content":"Oi"}]), "OK")
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertEqual(json.loads(request.data)["messages"][-1]["content"], "Oi")

    @patch("core.build_opener")
    def test_invalid_model_rejected_before_network(self, opener):
        with self.assertRaises(ValueError):
            core.ask_ollama("invalid model", [])
        opener.assert_not_called()

    @patch("core.build_opener")
    def test_reject_invalid_role(self, opener):
        with self.assertRaises(ValueError):
            core.ask_ollama("qwen3:1.7b", [{"role":"tool","content":"test"}])
        opener.assert_not_called()

    @patch("core.run_fixed")
    def test_git_read_only(self, run):
        with tempfile.TemporaryDirectory() as directory:
            core.git_status(directory)
            self.assertEqual(run.call_args.args[0],
                ("git", "--no-optional-locks", "-c", "core.fsmonitor=false", "status", "--short", "--branch"))

if __name__ == "__main__":
    unittest.main()

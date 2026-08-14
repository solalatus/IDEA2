import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).parents[1] / "idea2"))

from agent_ontology_export import cq_id, export_agent_cqs
from generation_utils import get_generation_number
from runner import (
    apply_prompt_profile, build_parser, get_agent_history_path, get_model_api_key,
    main, resolve_agent_scope,
)
from utils import load_history_from_file, load_source_paths, save_history_to_file


class AgentOntologyTests(unittest.TestCase):
    def test_profile_defaults_and_overrides(self):
        parser = build_parser()
        agent = parser.parse_args(["--agent-ontology", "--sources", "x.txt"])
        profile = apply_prompt_profile(agent)
        self.assertEqual(profile["temperature"], 0.2)
        self.assertEqual(profile["role"], "SYSTEM_ROLE_AGENT_ONTOLOGY")
        self.assertIn("future AI agent", profile["scope"])

        standard = apply_prompt_profile(parser.parse_args([]))
        self.assertEqual(standard["temperature"], 0.8)
        self.assertEqual(standard["role"], "SYSTEM_ROLE_A")

        explicit = parser.parse_args([
            "--agent-ontology", "--sources", "x.txt", "--temperature", "0.4",
            "--role", "SYSTEM_ROLE_C", "--agent-scope", "Narrow role",
        ])
        profile = apply_prompt_profile(explicit)
        self.assertEqual(profile["temperature"], 0.4)
        self.assertEqual(profile["role"], "SYSTEM_ROLE_C")
        self.assertEqual(profile["scope"], "Narrow role")

    def test_scope_file_and_mutual_exclusion(self):
        parser = build_parser()
        with tempfile.TemporaryDirectory() as directory:
            scope = Path(directory) / "scope.md"
            scope.write_text("Rôle with UTF-8", encoding="utf-8")
            args = parser.parse_args([
                "--agent-ontology", "--sources", "x.txt",
                "--agent-scope-file", str(scope),
            ])
            self.assertEqual(resolve_agent_scope(args), "Rôle with UTF-8")
        with self.assertRaises(SystemExit):
            parser.parse_args(["--agent-scope", "a", "--agent-scope-file", "b"])

    def test_recursive_source_loading_and_warnings(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "nested").mkdir()
            (root / "a.md").write_text("alpha", encoding="utf-8")
            (root / "nested" / "b.xsd").write_text("beta", encoding="utf-8")
            (root / "ignored.pdf").write_text("no", encoding="utf-8")
            combined, selected, names = load_source_paths([root])
            self.assertEqual(combined, "alpha\n\nbeta")
            self.assertEqual(selected, names)
            self.assertEqual(len(names), 2)

    def test_source_loader_rejects_empty_input(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "only.pdf").write_text("no", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "No supported source files"):
                load_source_paths([directory])

    def test_yaml_export_is_minimal_stable_and_deduplicated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cqs.yaml"
            export_agent_cqs(["What  is required?", "What is required?", "What differs?"], path)
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            rows = data["competency_questions"]
            self.assertEqual(len(rows), 2)
            self.assertEqual(set(rows[0]), {"id", "text"})
            self.assertEqual(rows[0]["id"], cq_id("What is required?"))
            self.assertNotEqual(rows[0]["id"], rows[1]["id"])

    def test_agent_yaml_advances_generation_number(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "assets" / "cqs").mkdir(parents=True)
            (root / "assets" / "cqs" / "g03_cqs.agent.yaml").write_text("", encoding="utf-8")
            with mock.patch("os.getcwd", return_value=directory):
                self.assertEqual(get_generation_number(), ("g04_cqs", 3))

    def test_custom_history_is_isolated_from_standard_history(self):
        with tempfile.TemporaryDirectory() as directory:
            custom = Path(directory) / "agent_history.json"
            save_history_to_file([{"role": "user", "content": "agent"}], "models/gemini-2.5-flash", custom)
            self.assertEqual(
                load_history_from_file("models/gemini-2.5-flash", custom)[0]["content"],
                "agent",
            )
        self.assertNotEqual(
            get_agent_history_path("models/gemini-2.5-flash"),
            get_agent_history_path("models/openai-gpt-4"),
        )

    @mock.patch("runner.get_openai_key", return_value="openai-key")
    @mock.patch("runner.get_gemini_key", return_value="gemini-key")
    def test_only_selected_model_provider_key_is_requested(self, gemini, openai):
        self.assertEqual(get_model_api_key("models/gemini-2.5-flash"), "gemini-key")
        gemini.assert_called_once_with()
        openai.assert_not_called()

        gemini.reset_mock()
        self.assertEqual(get_model_api_key("models/openai-gpt-4"), "openai-key")
        openai.assert_called_once_with()
        gemini.assert_not_called()

    def test_quick_mode_writes_yaml_without_optional_services(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "policy.md"
            source.write_text("Approval requires evidence.", encoding="utf-8")
            (root / "assets" / "cqs").mkdir(parents=True)

            previous_cwd = Path.cwd()
            try:
                # Model and history boundaries are mocked; the runner, source loader,
                # prompt/profile resolution, and automatic exporter remain real.
                import os
                os.chdir(root)
                with mock.patch("runner.get_model_api_key", return_value="key"), \
                     mock.patch("runner.get_llm_instance", return_value=object()), \
                     mock.patch("runner.run_cq_extraction", return_value=["What evidence is required?"]), \
                     mock.patch("runner.load_history_from_file", return_value=[]), \
                     mock.patch("runner.save_history_to_file"), \
                     mock.patch("runner.store_hash_text_combinations"), \
                     mock.patch("runner.get_notion_client") as notion:
                    main(["--agent-ontology", "--sources", str(source)])
                    notion.assert_not_called()
            finally:
                os.chdir(previous_cwd)

            output = yaml.safe_load((root / "assets" / "cqs" / "agent_cqs.yaml").read_text())
            self.assertEqual(output["competency_questions"][0]["text"], "What evidence is required?")


if __name__ == "__main__":
    unittest.main()

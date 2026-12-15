"""Run with python3 scripts/test-codex-patch.py."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from textwrap import dedent
import unittest

HOOK = Path(__file__).resolve().parents[1] / "hooks" / "codex-patch.py"


class CodexPatchTest(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.project = Path(work.name).resolve() / "project with spaces"
        self.project.mkdir()
        self.state = Path(work.name).resolve() / "state"
        self.state.mkdir()
        self.env = dict(os.environ, TMPDIR=str(self.state), CAUSAL_POWERS_DISABLED_HOOKS="")

    def apply(self, patch, **event_fields):
        event = dict(
            session_id="test-session", cwd=str(self.project), hook_event_name="PreToolUse",
            tool_name="apply_patch", tool_use_id="call_test", tool_input={"command": dedent(patch)},
        )
        event.update(event_fields)
        result = subprocess.run(
            [sys.executable, str(HOOK)], input=json.dumps(event), text=True,
            env=self.env, capture_output=True, check=True,
        )
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else {}

    def files(self, marker):
        path = self.state / f"cp-{marker}-test-session"
        return set(path.read_text().splitlines()) if path.exists() else set()

    def test_denied_batch_records_choices_only_on_retry(self):
        (self.project / "model.jl").write_text("using DataFrames\n")
        patch = '''
            *** Begin Patch
            *** Update File: model.jl
            @@
             using DataFrames
            +g = combine(groupby(df, :id), :y => sum)
            *** Add File: sample "β".R
            +df <- df %>% filter(year >= 2010)
            *** Add File: note.qmd
            +```{r}
            +df <- df %>% distinct(id)
            +```
            *** Add File: analysis.py
            +import pandas as pd
            +df = df.dropna(subset=["y"])
            *** Add File: README.md
            +*** Add File: fictional.R
            +An example call to filter(x).
            *** End Patch
        '''

        response = self.apply(patch)
        self.assertEqual(response["permissionDecision"], "deny")
        self.assertEqual(response["permissionDecisionReason"].count("first new r script"), 1)
        self.assertEqual(response["permissionDecisionReason"].count("first new python script"), 1)
        self.assertEqual(self.files("ref-pending"), set())
        self.assertEqual(self.files("ref-seen"), set())
        self.assertFalse((self.state / "cp-turn-code-test-session").exists())

        response = self.apply(patch)
        self.assertNotIn("permissionDecision", response)
        self.assertIn("The author's Julia voice", response["additionalContext"])
        self.assertEqual(
            self.files("ref-pending"),
            {str(self.project / path) for path in ('sample "β".R', "model.jl", "analysis.py", "note.qmd")},
        )
        self.assertTrue((self.state / "cp-turn-code-test-session").exists())

    def test_update_and_move_use_only_added_lines_and_destination(self):
        (self.project / "old.Rmd").write_text("df <- filter(df, x < 5)\ndf <- distinct(df, id)\n")
        (self.project / "model.r").write_text("fit <- lm(y ~ x, df)\nsummary(fit)\n")
        (self.project / "obsolete.py").write_text("df = df.dropna()\n")

        response = self.apply('''
            *** Begin Patch
            *** Update File: old.Rmd
            *** Move to: new.Rmd
            @@
             df <- filter(df, x < 5)
            -df <- distinct(df, id)
            +df <- df %>% drop_na(y)
            *** End of File
            *** Delete File: obsolete.py
            *** Update File: model.r
            @@
            -fit <- lm(y ~ x, df)
             summary(fit)
            *** End Patch
        ''')

        self.assertNotIn("permissionDecision", response)
        self.assertEqual(self.files("ref-pending"), {str(self.project / "new.Rmd")})
        self.assertEqual(self.files("ref-seen"), {"df <- df %>% drop_na(y)"})

    def test_no_state_for_irrelevant_or_malformed_patch(self):
        self.assertEqual(self.apply('''
            *** Begin Patch
            *** Add File: note.md
            +m <- feols(y ~ x, df)
            *** Delete File: obsolete.py
            *** End Patch
        '''), {})
        self.assertEqual(self.apply('''
            *** Begin Patch
            *** Add File: new.R
            +df <- subset(df, x > 0)
            *** Update File: old.R
            unknown hunk syntax
            *** End Patch
        '''), {})
        self.assertEqual(list(self.state.iterdir()), [])

    def test_referee_and_disabled_voice_keep_shared_behavior(self):
        patch = '''
            *** Begin Patch
            *** Add File: new.R
            +df <- subset(df, x > 0)
            *** End Patch
        '''
        self.assertEqual(self.apply(patch, agent_id="reader", agent_type="causal-powers-referee"), {})
        self.env["CAUSAL_POWERS_DISABLED_HOOKS"] = "script-voice"
        self.assertEqual(self.apply(patch), {})
        self.assertEqual(list(self.state.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

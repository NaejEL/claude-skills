# Issue #23: the Bash rules a cycle's agents need, checked against the allow rules, granted on request.

import json
import unittest

import helpers
from hcore import perms


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")


class CoversTest(unittest.TestCase):
    def test_exact_prefix_colon_and_bare_rules(self):
        self.assertTrue(perms.covers("Bash(git *)", "Bash(git *)"))
        self.assertTrue(perms.covers("Bash(git:*)", "Bash(git *)"))
        self.assertTrue(perms.covers("Bash", "Bash(npm test)"))
        self.assertTrue(perms.covers("Bash(npm *)", "Bash(npm test)"))
        self.assertFalse(perms.covers("Bash(npm test)", "Bash(npm *)"))
        self.assertFalse(perms.covers("Bash(git status)", "Bash(git *)"))
        self.assertFalse(perms.covers("Read", "Bash(git *)"))


class CheckGrantTest(helpers.TempDirCase):
    def setUp(self):
        super().setUp()
        self.home = self.tmp / "home"
        self.root = self.tmp / "p"
        write(self.root / "ci" / "factory.sh",
              'claude -p "/factory-run x" --allowedTools "Read,Edit,Bash(git *),Bash(python *),Bash(npm test)"\n')

    def test_missing_rules_are_listed_and_the_user_or_project_rules_cover_them(self):
        self.assertEqual(perms.cycle_needs(self.root), ["Bash(git *)", "Bash(python *)", "Bash(npm test)"])
        self.assertEqual(perms.check(self.root, self.home)["missing"],
                         ["Bash(git *)", "Bash(python *)", "Bash(npm test)"])
        write(self.home / ".claude" / "settings.json", {"permissions": {"allow": ["Bash(git:*)"]}})
        write(self.root / ".claude" / "settings.json", '{\n  // project\n  "permissions": {"allow": ["Bash(npm *)"]}\n}\n')
        self.assertEqual(perms.missing(self.root, self.home), ["Bash(python *)"])

    def test_grant_writes_only_the_local_settings_and_is_idempotent(self):
        write(self.root / ".claude" / "settings.local.json", '{\n  // mine\n  "permissions": {"allow": ["Bash(ls *)"]}\n}\n')
        done = perms.grant(self.root, self.home)
        self.assertEqual(done["added"], ["Bash(git *)", "Bash(python *)", "Bash(npm test)"])
        text = (self.root / ".claude" / "settings.local.json").read_text(encoding="utf-8")
        self.assertIn("// mine", text)
        self.assertFalse((self.root / ".claude" / "settings.json").exists())
        self.assertEqual(perms.missing(self.root, self.home), [])
        self.assertEqual(perms.grant(self.root, self.home)["added"], [])

    def test_the_stamp_chain_list_wins_over_ci(self):
        write(self.root / ".claude" / "harness.json", {"chain": {"allowed_tools": ["Read", "Bash(make *)"]}})
        self.assertEqual(perms.cycle_needs(self.root), ["Bash(make *)"])

    def test_cli(self):
        res = helpers.harness(["permissions", "check", "--root", str(self.root)], self.root)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("Bash(npm test)", json.loads(res.stdout)["needed"])


if __name__ == "__main__":
    unittest.main()

import subprocess
import tempfile
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "check-spec-links.py"


class LinkChecks(unittest.TestCase):
    def run_check(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            names = {"tools/check-spec-links.py": SCRIPT.read_text(), **files}
            for name, content in names.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            return subprocess.run(
                ["python3", str(root / "tools/check-spec-links.py")],
                capture_output=True, text=True, cwd="/", check=False
            )

    def test_stable_anchor_survives_renumbering(self):
        for number in (6, 7):
            with self.subTest(number=number):
                r = self.run_check({
                    "README.md": "[Core events][core]\n\n[core]: docs/core.md#spec-events\n",
                    "docs/core.md": (
                        '<a name="spec-events"></a>\n<a name="6-events"></a>\n\n'
                        f'## {number}. Events\n\n[Same page](#spec-events)\n'
                    ),
                })
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_file_and_fragment_have_source_lines(self):
        r = self.run_check({
            "README.md": "# Links\n\n[Missing](absent.md)\n\n[Typo](docs/core.md#spec-typo)\n",
            "docs/core.md": "# Core\n",
        })
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("README.md:3: missing local target", r.stderr)
        self.assertIn("README.md:5: no anchor #spec-typo in docs/core.md", r.stderr)

    def test_reject_link_to_old_alias_even_when_it_resolves(self):
        r = self.run_check({
            "README.md": '[Read](#6-events)\n\n<a name="6-events"></a>\n\n## 7. Events\n',
        })
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("use a stable named anchor instead of #6-events", r.stderr)

    def test_reject_numbered_label_and_wrapped_numbered_prose(self):
        r = self.run_check({
            "README.md": (
                '[Core §6](#spec-events)\n\nSee section\n6.2.\n\n'
                '<a name="spec-events"></a>\n\n## Events\n'
            ),
        })
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("instead of '§6'", r.stderr)
        self.assertIn("instead of 'section 6'", r.stderr)

    def test_reject_duplicate_anchor(self):
        r = self.run_check({"README.md": '<a name="one"></a>\n\n<a name="one"></a>\n'})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("README.md:3: duplicate anchor #one", r.stderr)

    def test_reject_legacy_alias_shadowing_different_heading(self):
        r = self.run_check({"README.md": '<a name="6-events"></a>\n\n## 7. Events\n\n## 6. Events\n'})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("#6-events shadows a different heading", r.stderr)

    def test_external_links_examples_and_ordinary_heading_links(self):
        r = self.run_check({"README.md": (
            '# Title\n\n[Title](#title) [RFC §10](https://example.org/rfc#section-10)\n\n'
            '\x60\x60\x60md\n<a name="same"></a>\n[Absent](missing.md)\nSee section 8.\n'
            '\x60\x60\x60\n\n<a name="same"></a>\n'
        )})
        self.assertEqual(r.returncode, 0, r.stderr)

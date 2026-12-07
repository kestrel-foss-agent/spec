from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

from markdown_it import MarkdownIt


spec = spec_from_file_location(
    "lint_markdown", Path(__file__).resolve().parents[1] / "lint-markdown.py"
)
markdown = module_from_spec(spec)
spec.loader.exec_module(markdown)


class MarkdownLint(unittest.TestCase):
    def lint(self, source):
        return list(markdown.lint(source, MarkdownIt("commonmark").enable("table")))

    def test_closed_markers_of_equal_or_greater_length(self):
        for source in ("\x60\x60\x60\n\x60\x60\x60", "~~~~md\n~~~\n\n~~~~~\n"):
            with self.subTest(source=source):
                self.assertEqual(self.lint(source), [])

    def test_unclosed_at_eof(self):
        for source in ("# Title\n\n~~~text\nbody", "# Title\n\n~~~text\nbody\n",
                       "# Title\n\n~~~text", "# Title\n\n~~~text\n\n"):
            with self.subTest(source=source):
                self.assertEqual(self.lint(source), [(3, "unclosed fenced code block")])

    def test_shorter_fence_does_not_close(self):
        self.assertEqual(self.lint("~~~~\nbody\n~~~"), [(1, "unclosed fenced code block")])

    def test_nested_fences(self):
        self.assertEqual(self.lint("> ~~~\n> example\n> ~~~\n\n- ~~~\n  example\n  ~~~"), [])
        self.assertEqual(self.lint("> ~~~\n> example\n\nParagraph"),
                         [(1, "unclosed fenced code block")])
        self.assertEqual(self.lint("- ~~~\n  example\n\nParagraph"),
                         [(1, "unclosed fenced code block")])

    def test_mistyped_headings(self):
        self.assertEqual(self.lint("# Title\n\n##Missing space\n\n####### Too many\n"),
                         [(3, "heading needs 1–6 hashes followed by a space"),
                          (5, "heading needs 1–6 hashes followed by a space")])

    def test_ignore_headings_and_markers_in_literal_text(self):
        self.assertEqual(self.lint(
            "# Title\n\n#overnet is a channel.\n\n"
            "~~~md\n##literal\n\x60\x60\x60\n~~~\n\n    ~~~literal\n"
        ), [])

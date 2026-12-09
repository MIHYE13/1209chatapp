from html.parser import HTMLParser
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = ROOT / "App" / "Web" / "index.html"


class InputCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.inputs: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "input":
            self.inputs.append(dict(attrs))


class FrontendSecurityTest(unittest.TestCase):
    def test_teacher_code_has_no_default_value(self) -> None:
        html = INDEX_PATH.read_text(encoding="utf-8")
        parser = InputCollector()
        parser.feed(html)

        teacher_inputs = [item for item in parser.inputs if item.get("name") == "teacherCode"]
        self.assertEqual(len(teacher_inputs), 1)
        teacher_input = teacher_inputs[0]

        self.assertEqual(teacher_input.get("type"), "password")
        self.assertIn("required", teacher_input)
        self.assertNotIn("value", teacher_input)
        self.assertNotIn("teacher-demo", html)


if __name__ == "__main__":
    unittest.main()

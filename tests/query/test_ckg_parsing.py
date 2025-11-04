import json
import tempfile
from pathlib import Path

from fm_agent.tools.ckg_tool import CKGTool


def _write_python_module(root: Path):
    code = """\nclass Alpha:
    def method_one(self, x):
        return x * 2

    def method_two(self):
        return 'ok'

class Beta:
    pass

"""
    (root / "module.py").write_text(code, encoding="utf-8")


def test_ckg_tool_json_output_for_class():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        _write_python_module(tmp_path)
        tool = CKGTool()
        # Query existing class
        res = tool.run({
            "command": "search_class",
            "path": str(tmp_path),
            "identifier": "Alpha",
            "print_body": False,
            "output_format": "json",
        })
        assert res.error is None, f"Unexpected error: {res.error}"
        data = json.loads(res.output)
        assert data, "Expected at least one entry for class Alpha"
        entry = data[0]
        assert entry["kind"] == "class"
        assert entry["file_path"].endswith("module.py")
        assert entry["start_line"] < entry["end_line"]


def test_ckg_tool_not_found_returns_empty_json_list():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        _write_python_module(tmp_path)
        tool = CKGTool()
        res = tool.run({
            "command": "search_class",
            "path": str(tmp_path),
            "identifier": "NonExistent",
            "print_body": False,
            "output_format": "json",
        })
        # Should produce an empty JSON array ("[]")
        assert res.error is None
        assert res.output.strip() == "[]"


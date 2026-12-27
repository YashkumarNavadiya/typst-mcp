import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from typst_mcp.server import TOOLS, handle_rpc_request


def test_typst_template_and_compile_mock(tmp_path: Path):
    assert len(TOOLS) == 2
    typ_out = str(tmp_path / "report.typ")
    pdf_out = str(tmp_path / "report.pdf")

    res = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "typst_build", "arguments": {"action": "create_template", "params": {"template": "report", "output_path": typ_out, "title": "BingoOS Report"}}}})
    assert Path(typ_out).is_file()

    with patch("typst_mcp.server.shutil.which", return_value="/usr/bin/typst"), patch(
        "typst_mcp.server.subprocess.run", return_value=MagicMock(returncode=0, stdout="", stderr="")
    ):
        comp = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "typst_build", "arguments": {"action": "compile", "params": {"input_path": typ_out, "output_path": pdf_out}}}})
        assert json.loads(comp["result"]["content"][0]["text"])["output_path"] == str(Path(pdf_out).resolve())

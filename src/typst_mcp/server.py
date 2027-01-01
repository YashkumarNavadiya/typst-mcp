from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from typst_mcp.http_transport import serve_http

logger = logging.getLogger("typst_mcp")

TEMPLATES = {
    "report": '#set page(margin: 2cm)\n#set text(font: "Linux Libertine", size: 11pt)\n\n= {title}\n\n{body}\n',
    "invoice": '#set page(margin: 1.8cm)\n= INVOICE: {title}\n\n#line(length: 100%)\n\n{body}\n',
    "slides": '#set page(paper: "presentation-16-9", margin: 1.5cm)\n#set text(size: 20pt)\n\n= {title}\n\n{body}\n',
    "letter": '#set page(margin: 2.5cm)\n= {title}\n\n{body}\n',
}


TOOLS: list[dict[str, Any]] = [
    {
        "name": "typst_status",
        "description": "Check typst CLI availability and version",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "typst_build",
        "description": "Typst ops: compile, compile_inline, export_images, create_template, query, list_fonts",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "compile",
                        "compile_inline",
                        "export_images",
                        "create_template",
                        "query",
                        "list_fonts"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    }
]


def _check_allowed_path(path: str) -> Path:
    resolved = Path(path).expanduser().resolve()
    roots_raw = os.environ.get("TYPST_MCP_ALLOWED_ROOTS", "").strip()
    if not roots_raw:
        return resolved
    roots = [Path(r).expanduser().resolve() for r in roots_raw.split(os.pathsep) if r.strip()]
    for root in roots:
        if resolved == root or root in resolved.parents:
            return resolved
    raise PermissionError(f"Path '{resolved}' is outside TYPST_MCP_ALLOWED_ROOTS")


def _typst_bin() -> str:
    override = os.environ.get("TYPST_MCP_BIN")
    if override and (Path(override).exists() or shutil.which(override)):
        return override
    found = shutil.which("typst")
    if not found:
        raise RuntimeError("'typst' CLI not found in PATH")
    return found


def _dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "typst_status":
        tb = shutil.which("typst")
        ver = subprocess.run([tb, "--version"], capture_output=True, text=True, check=False).stdout.strip() if tb else None  # nosec B603
        return {"typst": tb, "version": ver}

    if name == "typst_build":
        act = args["action"]
        p = args.get("params", {})

        if act == "create_template":
            tpl = str(p.get("template", "report"))
            if tpl not in TEMPLATES:
                raise ValueError(f"Unknown template: {tpl}")
            out = _check_allowed_path(p["output_path"])
            out.parent.mkdir(parents=True, exist_ok=True)
            content = TEMPLATES[tpl].format(title=p.get("title", "Untitled"), body=p.get("body", "Content goes here."))
            out.write_text(content, encoding="utf-8")
            return {"output_path": str(out), "template": tpl}

        tb = _typst_bin()
        if act == "list_fonts":
            proc = subprocess.run([tb, "fonts"], capture_output=True, text=True, timeout=20, check=False)  # nosec B603
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip())
            fonts = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            return {"count": len(fonts), "fonts": fonts[:200]}

        if act == "compile":
            inp = _check_allowed_path(p["input_path"])
            out = _check_allowed_path(p["output_path"])
            out.parent.mkdir(parents=True, exist_ok=True)
            proc = subprocess.run([tb, "compile", str(inp), str(out)], capture_output=True, text=True, timeout=60, check=False)  # nosec B603
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip())
            return {"output_path": str(out)}

        if act == "export_images":
            inp = _check_allowed_path(p["input_path"])
            out_dir = _check_allowed_path(p["output_dir"])
            out_dir.mkdir(parents=True, exist_ok=True)
            fmt = str(p.get("format", "png")).lower()
            ppi = int(p.get("ppi", 144))
            pattern = str(out_dir / f"{inp.stem}-{{p}}.{fmt}")
            proc = subprocess.run([tb, "compile", "--format", fmt, "--ppi", str(ppi), str(inp), pattern], capture_output=True, text=True, timeout=60, check=False)  # nosec B603
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip())
            files = sorted(str(f) for f in out_dir.glob(f"{inp.stem}-*.{fmt}"))
            return {"output_dir": str(out_dir), "files": files}

        if act == "compile_inline":
            out = _check_allowed_path(p["output_path"])
            out.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory() as td:
                src = Path(td) / "doc.typ"
                src.write_text(str(p["source"]), encoding="utf-8")
                proc = subprocess.run([tb, "compile", str(src), str(out)], capture_output=True, text=True, timeout=60, check=False)  # nosec B603
                if proc.returncode != 0:
                    raise RuntimeError(proc.stderr.strip())
            return {"output_path": str(out)}

        if act == "query":
            inp = _check_allowed_path(p["input_path"])
            selector = str(p["selector"])
            proc = subprocess.run([tb, "query", str(inp), selector], capture_output=True, text=True, timeout=30, check=False)  # nosec B603
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip())
            return {"result": json.loads(proc.stdout)}

        raise ValueError(f"Unknown action: {act}")

    raise ValueError(f"Unknown tool: {name}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}, "prompts": {}, "resources": {}}, "serverInfo": {"name": "typst-mcp", "version": "0.2.0"}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": [{"name": "compile_report", "description": "Generate and compile a Typst report to PDF", "arguments": [{"name": "title", "required": True}]}]}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": [{"uri": "typst://templates", "name": "Typst Templates", "mimeType": "application/json"}]}}
    if method == "resources/read":
        uri = str((req.get("params") or {}).get("uri") or "")
        if uri == "typst://templates":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(list(TEMPLATES.keys()))}]}}
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown resource: {uri}"}}
    if method == "tools/call":
        params = req.get("params", {})
        try:
            res = _dispatch_tool(params.get("name", ""), params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2)}]}}
        except Exception as exc:
            logger.exception("Tool failed")
            return {"jsonrpc": "2.0", "id": req_id, "result": {"isError": True, "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}]}}
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> None:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--http", action="store_true", help="Run Streamable HTTP transport instead of stdio")
    parser.add_argument("--host", default=os.environ.get("MCP_HTTP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MCP_HTTP_PORT", "8000")))
    args, _ = parser.parse_known_args()
    if args.http or os.environ.get("MCP_TRANSPORT", "").strip().lower() == "http":
        serve_http(server_name="typst-mcp", tools_count=len(TOOLS), rpc_handler=handle_rpc_request, host=args.host, port=args.port)
        return
    logging.basicConfig(stream=sys.stderr, level=getattr(logging, os.environ.get("LOG_LEVEL", "WARNING").upper(), logging.WARNING))
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()

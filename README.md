# typst-mcp

[![Typst MCP server](https://mcprush.com/badge/typst-mcp/card.svg)](https://mcprush.com/to/typst-mcp?ref=badge)

[![PyPI](https://img.shields.io/pypi/v/typst-mcp.svg)](https://pypi.org/project/typst-mcp/) [![CI](https://github.com/YashkumarNavadiya/typst-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/YashkumarNavadiya/typst-mcp/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![MCP Registry](https://img.shields.io/badge/MCP_Registry-Published-38bdf8.svg)](https://registry.modelcontextprotocol.io/)

Token-efficient Model Context Protocol (MCP) server for Typst (compile .typ to PDF/PNG/SVG, inline markup compilation, and templates)

## Highlights

- **Zero runtime dependencies** — pure Python standard library (`urllib`, `json`, `subprocess`, `ssl`), minimal supply-chain footprint.
- **Token-efficient output** — compact structured JSON responses designed to conserve LLM context.
- **Dual transport** — `stdio` (default for desktop clients) and `--http` (Streamable HTTP on `127.0.0.1:8000/mcp`).

## Quickstart & Client Configuration

### Claude Desktop / Cursor / VS Code (`uvx`)

```json
{
  "mcpServers": {
    "typst": {
      "command": "uvx",
      "args": [
        "typst-mcp"
      ],
      "env": {
        "TYPST_MCP_ALLOWED_ROOTS": "your-typst-mcp-allowed-roots",
        "TYPST_MCP_BIN": "your-typst-mcp-bin"
      }
    }
  }
}
```

### CLI Usage (`pip` / `pipx`)

```bash
pip install typst-mcp
typst-mcp           # stdio (default)
typst-mcp --http    # Streamable HTTP on 127.0.0.1:8000/mcp
```

## Tools (2)

| Tool | Description | Parameters |
|---|---|---|
| `typst_status` | Check typst CLI availability and version | — |
| `typst_build` | Typst ops: compile, compile_inline, export_images, create_template, query, list_fonts | `action`*, `params` |

*Parameters marked with `*` are required.*

## Environment Variables

| Variable | Required | Secret | Description |
|---|---|---|---|
| `TYPST_MCP_ALLOWED_ROOTS` | No | No | Configuration value for TYPST_MCP_ALLOWED_ROOTS |
| `TYPST_MCP_BIN` | No | No | Configuration value for TYPST_MCP_BIN |

## Security & License

- Scanned with `bandit` and tested with `pytest` on every commit via GitHub Actions CI.
- Dependabot vulnerability alerts and automated security updates enabled.
- **License:** MIT — see [LICENSE](LICENSE).

<!-- mcp-name: io.github.YashkumarNavadiya/typst-mcp -->

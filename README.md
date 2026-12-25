# Scoped Workspace MCP

A small read-only Model Context Protocol server, adapted from a local workspace-discovery utility. It lets an MCP client list, search, and read small text files inside a folder the operator explicitly authorizes. It does not mount cloud storage, contain account credentials, or modify files.

## Usage

Requires Python 3.10+ and the MCP Python SDK listed in requirements.txt.

    python -m pip install -r requirements.txt

Set WORKSPACE_ROOT to the directory you intentionally want the client to read, then launch server.py using stdio transport. Use the full local path to server.py in your MCP configuration. No default directory or API token is embedded.

## Security boundaries

Absolute paths, parent traversal, paths that resolve outside the configured root, hidden or credential-like filenames, and unsafe symlink/junction traversal are rejected. File reads are limited to supported text types and 128 KiB; directory search is bounded. Only authorize a workspace whose ordinary text files are safe for your chosen client to read. This is not a substitute for OS permission isolation.

## Tests

    python -m unittest -v test_server

No write, deletion, or sharing tools are exposed. Original code is MIT licensed.

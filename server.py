"""Read-only MCP tools scoped to a directory explicitly selected by the operator."""
from pathlib import Path
import hashlib
import os
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Scoped Workspace")
TEXT_EXTS = {".txt", ".md", ".csv", ".json", ".jsonl", ".yaml", ".yml", ".html", ".css", ".js", ".ts", ".py"}
MAX_BYTES = 131072
BLOCKED_PARTS = {".git", ".env", ".ssh", ".aws", ".config", "credentials", "secrets"}

def root_path() -> Path:
    value = os.environ.get("WORKSPACE_ROOT")
    if not value:
        raise RuntimeError("Set WORKSPACE_ROOT to an explicitly authorized directory.")
    root = Path(value).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("WORKSPACE_ROOT must be a directory.")
    return root

def allowed_part(part: str) -> bool:
    low = part.casefold()
    return not (low in BLOCKED_PARTS or low.startswith(".env.") or low.endswith((".pem", ".key")) or low.startswith("."))

def locate(relative: str = ".") -> Path:
    root = root_path()
    rel = Path(relative)
    if rel.is_absolute() or rel.drive or any(p == ".." or not allowed_part(p) for p in rel.parts):
        raise ValueError("Use an allowed workspace-relative path.")
    candidate = (root / rel).resolve(strict=True)
    if not candidate.is_relative_to(root):
        raise ValueError("Path outside authorized workspace.")
    if any(not allowed_part(p) for p in candidate.relative_to(root).parts):
        raise ValueError("Hidden or credential-like paths are excluded.")
    return candidate

def safe_child(path: Path) -> bool:
    try:
        if path.is_symlink() or not allowed_part(path.name):
            return False
        if hasattr(path, "is_junction") and path.is_junction():
            return False
        return path.resolve(strict=True).is_relative_to(root_path())
    except (OSError, ValueError):
        return False

def entry(path: Path) -> dict:
    return {"path": str(path.relative_to(root_path())), "is_directory": path.is_dir(), "bytes": None if path.is_dir() else path.stat().st_size}

@mcp.tool()
def workspace_status() -> dict:
    """Check whether the explicitly configured workspace exists."""
    return {"ready": root_path().is_dir(), "mode": "read-only"}

@mcp.tool()
def list_files(relative: str = ".", limit: int = 100) -> list[dict]:
    """List allowed files immediately inside a workspace-relative directory."""
    directory = locate(relative)
    if not directory.is_dir():
        raise ValueError("Expected a directory.")
    return [entry(x) for x in sorted(directory.iterdir(), key=lambda x: x.name.casefold()) if safe_child(x)][:max(1, min(limit, 200))]

@mcp.tool()
def search_files(query: str, limit: int = 50) -> list[dict]:
    """Find files by name inside the selected workspace, with bounded traversal."""
    root = root_path()
    found = []
    visited = 0
    for parent, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if safe_child(Path(parent) / d)]
        for name in files:
            visited += 1
            if visited > 20000 or len(found) >= max(1, min(limit, 100)):
                return found
            path = Path(parent) / name
            if query.casefold() in name.casefold() and safe_child(path):
                found.append(entry(path))
    return found

@mcp.tool()
def read_text(relative: str) -> dict:
    """Read an allowed text file of at most 128 KiB and return its checksum."""
    p = locate(relative)
    if not p.is_file() or p.suffix.lower() not in TEXT_EXTS:
        raise ValueError("Supported text files only.")
    if p.stat().st_size > MAX_BYTES:
        raise ValueError("File exceeds 128 KiB.")
    with p.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("File exceeds 128 KiB.")
    return {"text": data.decode("utf-8-sig"), "sha256": hashlib.sha256(data).hexdigest()}

if __name__ == "__main__":
    root_path()  # fail closed if no root was configured
    mcp.run(transport="stdio")

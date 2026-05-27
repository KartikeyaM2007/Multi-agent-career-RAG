from __future__ import annotations

from pathlib import Path

from app.schemas.document import DocumentChunk

CODE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".java", ".go", ".rs", ".cpp", ".c", ".h",
    ".cs", ".php", ".rb", ".swift", ".kt", ".sql", ".md", ".yml", ".yaml", ".json",
    ".toml", ".ini", ".env.example", ".css", ".scss", ".html",
}

SKIP_DIRS = {
    ".git", "node_modules", "venv", ".venv", "__pycache__", ".next", "dist", "build", "target",
    ".turbo", ".cache", "coverage",
}


def should_index_file(path: Path) -> bool:
    if any(part in SKIP_DIRS for part in path.parts):
        return False
    if path.name.endswith(".lock"):
        return False
    if path.suffix.lower() in CODE_EXTENSIONS:
        return True
    return path.name in {"Dockerfile", "Makefile", "README", ".env.example"}


def split_code_file(path: Path, repo_root: Path, max_chars: int = 7000) -> list[DocumentChunk]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    if not text.strip() or len(text) > 300_000:
        return []

    relative = str(path.relative_to(repo_root)).replace("\\", "/")
    lines = text.splitlines()
    chunks: list[DocumentChunk] = []
    step = 150
    overlap = 25
    index = 0
    start = 0
    while start < len(lines):
        window_lines = lines[start : start + step]
        body = "\n".join(window_lines)
        if len(body) > max_chars:
            body = body[:max_chars]
        chunks.append(
            DocumentChunk(
                text=body,
                source="github",
                title=relative,
                metadata={
                    "path": relative,
                    "language": path.suffix.lstrip(".") or path.name,
                    "chunk_index": index,
                    "line_start": start + 1,
                    "line_end": min(len(lines), start + step),
                },
            )
        )
        index += 1
        if start + step >= len(lines):
            break
        start += step - overlap
    return chunks

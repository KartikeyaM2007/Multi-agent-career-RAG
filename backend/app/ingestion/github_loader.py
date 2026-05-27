from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from app.ingestion.code_splitter import should_index_file, split_code_file
from app.schemas.document import DocumentChunk


def load_github_repo(repo_url: str, branch: str | None = None, max_files: int = 120) -> list[DocumentChunk]:
    """Clone and chunk a public GitHub repo.

    Requires git on PATH. Dockerfile installs git; on Windows install Git for Windows.
    """

    tmp_dir = Path(tempfile.mkdtemp(prefix="career_rag_repo_"))
    try:
        clone_cmd = ["git", "clone", "--depth", "1"]
        if branch:
            clone_cmd.extend(["--branch", branch])
        clone_cmd.extend([repo_url, str(tmp_dir)])
        subprocess.run(clone_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)

        chunks: list[DocumentChunk] = []
        indexed = 0
        for file_path in tmp_dir.rglob("*"):
            if indexed >= max_files:
                break
            if not file_path.is_file() or not should_index_file(file_path):
                continue
            file_chunks = split_code_file(file_path, tmp_dir)
            for chunk in file_chunks:
                chunk.metadata["repo_url"] = repo_url
                chunk.metadata["branch"] = branch or "default"
            chunks.extend(file_chunks)
            indexed += 1
        return chunks
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

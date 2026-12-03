import io
import os
import tarfile

# Mirrors blsproject's cicd_pipeline_source_correlation_scanner tool
# (tools/categories/ci_cd_security/cicd_pipeline_source_correlation_scanner.py)
# exactly, so a repo that would pass server-side never gets rejected
# locally, and a repo that would be rejected fails fast here instead of
# after an upload.
DEFAULT_EXCLUDED_DIR_NAMES = {".git", "node_modules", "vendor", "dist", "build", "venv", ".venv", "__pycache__", ".tox"}
MAX_SINGLE_FILE_BYTES = 200_000
MAX_TOTAL_EXTRACTED_BYTES = 100 * 1024 * 1024
MAX_FILE_COUNT = 2000
MAX_ARCHIVE_UPLOAD_BYTES = 50 * 1024 * 1024


class ArchiveTooLargeError(Exception):
    pass


def iter_repo_files(repo_path, excluded_dir_names=DEFAULT_EXCLUDED_DIR_NAMES):
    """Yields (relative_path, absolute_path) for every regular file under
    repo_path, skipping excluded directories and skipping any file over
    the per-file size cap before it's even read."""
    repo_path = os.path.abspath(repo_path)
    for root, dirs, filenames in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in excluded_dir_names]
        for filename in filenames:
            abs_path = os.path.join(root, filename)
            try:
                size = os.path.getsize(abs_path)
            except OSError:
                continue
            if size > MAX_SINGLE_FILE_BYTES:
                continue
            rel_path = os.path.relpath(abs_path, repo_path).replace(os.sep, "/")
            yield rel_path, abs_path


def build_repo_archive(repo_path, excluded_dir_names=DEFAULT_EXCLUDED_DIR_NAMES) -> bytes:
    """Packages repo_path into an in-memory .tar.gz, applying the same
    default excludes and per-file/total-size/file-count caps the server
    enforces -- failing fast locally with a clear error instead of
    uploading something the server would reject anyway."""
    buffer = io.BytesIO()
    total_bytes = 0
    file_count = 0
    with tarfile.open(fileobj=buffer, mode="w:gz") as tf:
        for rel_path, abs_path in iter_repo_files(repo_path, excluded_dir_names):
            file_count += 1
            if file_count > MAX_FILE_COUNT:
                raise ArchiveTooLargeError(f"Repository has more than {MAX_FILE_COUNT} scannable files.")
            total_bytes += os.path.getsize(abs_path)
            if total_bytes > MAX_TOTAL_EXTRACTED_BYTES:
                raise ArchiveTooLargeError("Repository's scannable contents exceed the size limit.")
            tf.add(abs_path, arcname=rel_path, recursive=False)

    archive_bytes = buffer.getvalue()
    if len(archive_bytes) > MAX_ARCHIVE_UPLOAD_BYTES:
        raise ArchiveTooLargeError(
            f"Compressed archive ({len(archive_bytes)} bytes) exceeds the {MAX_ARCHIVE_UPLOAD_BYTES}-byte upload limit."
        )
    return archive_bytes

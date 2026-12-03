import json
import urllib.error
import urllib.request
import uuid


class ApiError(Exception):
    def __init__(self, status_code, message):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _encode_multipart(files: dict):
    """Minimal multipart/form-data encoder -- stdlib only, no 'requests'
    dependency, so a GitHub Action step can run this with zero pip
    install."""
    boundary = uuid.uuid4().hex
    parts = []
    for name, (filename, content) in files.items():
        parts.append(f"--{boundary}".encode())
        parts.append(f'Content-Disposition: form-data; name="{name}"; filename="{filename}"'.encode())
        parts.append(b"Content-Type: application/octet-stream")
        parts.append(b"")
        parts.append(content)
    parts.append(f"--{boundary}--".encode())
    parts.append(b"")
    body = b"\r\n".join(parts)
    return body, f"multipart/form-data; boundary={boundary}"


def execute_tool(api_base: str, api_key: str, tool_key: str, archive_bytes: bytes,
                  archive_filename: str = "repo.tar.gz", timeout: int = 300) -> dict:
    """POSTs the archive to /tools/<tool_key>/execute/ and returns the
    parsed JSON response. The server runs the tool synchronously and
    returns the full ToolResult in the same response -- no polling
    needed."""
    url = f"{api_base.rstrip('/')}/tools/{tool_key}/execute/"
    body, content_type = _encode_multipart({"repo_archive": (archive_filename, archive_bytes)})
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Authorization": f"Api-Key {api_key}", "Content-Type": content_type},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body_text)
            message = parsed.get("message") or parsed.get("detail") or body_text
        except json.JSONDecodeError:
            message = body_text
        raise ApiError(e.code, message) from e
    except urllib.error.URLError as e:
        raise ApiError(0, str(e.reason)) from e

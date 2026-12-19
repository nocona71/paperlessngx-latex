"""Upload a test PDF through Paperless-ngx's public API."""

import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen
import uuid


def _request_json(base_url, path, token=None, data=None, content_type="application/json"):
    headers = {"Accept": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Token {token}"
    if data is not None:
        headers["Content-Type"] = content_type
    request = Request(urljoin(f"{base_url.rstrip('/')}/", path), data=data, headers=headers)
    with urlopen(request, timeout=15) as response:
        return json.loads(response.read())


def _records(payload, endpoint):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("results"), list):
        return payload["results"]
    raise RuntimeError(f"Paperless returned an invalid {endpoint} response")


def _multipart_pdf(pdf_path, title):
    boundary = f"paperlessngx-e2e-{uuid.uuid4().hex}"
    contents = pdf_path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="title"\r\n\r\n'
        f"{title}\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="document"; filename="attachment.pdf"\r\n'
        "Content-Type: application/pdf\r\n\r\n"
    ).encode("utf-8") + contents + f"\r\n--{boundary}--\r\n".encode("ascii")
    return body, f"multipart/form-data; boundary={boundary}"


def wait_for_paperless(base_url, timeout):
    deadline = time.monotonic() + timeout
    started_at = time.monotonic()
    last_error = None
    last_report = time.monotonic()
    print(f"Waiting for Paperless API at {base_url}...", flush=True)
    while time.monotonic() < deadline:
        try:
            with urlopen(urljoin(f"{base_url.rstrip('/')}/", ""), timeout=5):
                print("Paperless API is ready.", flush=True)
                return
        except URLError as error:
            last_error = error
            now = time.monotonic()
            if now - last_report >= 5:
                print(
                    f"Paperless is not ready after {int(now - started_at)}s: "
                    f"{error}. Retrying...",
                    flush=True,
                )
                last_report = now
            time.sleep(2)
    raise RuntimeError(f"Paperless API did not become ready at {base_url}") from last_error


def seed_document(base_url, username, password, pdf_path, timeout=300, title=None):
    pdf_path = Path(pdf_path)
    if title is None:
        title = f"paperlessngx-e2e-{uuid.uuid4().hex}"
    deadline = time.monotonic() + timeout
    wait_for_paperless(base_url, max(0, deadline - time.monotonic()))
    print("Requesting a Paperless API token...", flush=True)
    credentials = json.dumps({"username": username, "password": password}).encode()
    token_response = _request_json(base_url, "api/token/", data=credentials)
    token = token_response.get("token") if isinstance(token_response, dict) else None
    if not isinstance(token, str) or not token:
        raise RuntimeError("Paperless did not return an API token")

    body, content_type = _multipart_pdf(pdf_path, title)
    print("Uploading the generated PDF fixture...", flush=True)
    upload_response = _request_json(
        base_url,
        "api/documents/post_document/",
        token=token,
        data=body,
        content_type=content_type,
    )
    if isinstance(upload_response, str):
        task_id = upload_response
    elif isinstance(upload_response, dict):
        task_id = upload_response.get("task_id")
    else:
        task_id = None
    if not isinstance(task_id, str) or not task_id:
        raise RuntimeError("Paperless did not return a document-consumption task ID")

    task_query = urlencode({"task_id": task_id})
    print("Waiting for Paperless to process the uploaded PDF...", flush=True)
    task_started_at = time.monotonic()
    last_report = task_started_at
    last_status = None
    while time.monotonic() < deadline:
        tasks = _records(
            _request_json(base_url, f"api/tasks/?{task_query}", token),
            "task",
        )
        task = next(
            (item for item in tasks if item.get("task_id") == task_id),
            None,
        )
        if task is not None:
            status = task.get("status")
            if not isinstance(status, str):
                raise RuntimeError("Paperless returned a task without a status")
            status = status.upper()
            if status == "FAILURE":
                raise RuntimeError(f"Paperless failed to consume the test PDF: {task}")
            if status == "SUCCESS":
                print("Paperless document processing completed.", flush=True)
                break
            if status not in {"PENDING", "STARTED", "RETRY", "RECEIVED", "QUEUED"}:
                raise RuntimeError(f"Paperless returned an unknown task status: {status}")
            now = time.monotonic()
            if status != last_status:
                print(f"Paperless task status: {status.lower()}.", flush=True)
                last_status = status
                last_report = now
            elif now - last_report >= 5:
                print(
                    f"Still waiting for Paperless task {task_id} "
                    f"({int(now - task_started_at)}s elapsed; status: {status.lower()}).",
                    flush=True,
                )
                last_report = now
        elif time.monotonic() - last_report >= 5:
            print(
                f"Still waiting for Paperless task {task_id} "
                f"({int(time.monotonic() - task_started_at)}s elapsed; task not listed yet).",
                flush=True,
            )
            last_report = time.monotonic()
        time.sleep(2)
    else:
        raise TimeoutError(f"Paperless did not finish consuming task {task_id}")

    document_query = urlencode({"title_search": title})
    print("Looking up the generated Paperless document ID...", flush=True)
    last_report = time.monotonic()
    while time.monotonic() < deadline:
        documents = _records(
            _request_json(
                base_url,
                f"api/documents/?{document_query}",
                token,
            ),
            "document search",
        )
        matches = [item for item in documents if item.get("title") == title]
        if matches:
            if len(matches) != 1 or not isinstance(matches[0].get("id"), int):
                raise RuntimeError("Paperless returned an ambiguous test document")
            print(f"Found Paperless document ID {matches[0]['id']}.", flush=True)
            return matches[0]["id"], token
        now = time.monotonic()
        if now - last_report >= 5:
            print("The document is not indexed yet; continuing to wait...", flush=True)
            last_report = now
        time.sleep(2)
    raise TimeoutError(f"Paperless did not expose the consumed test document {title}")

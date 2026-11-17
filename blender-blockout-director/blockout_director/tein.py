"""Minimal client for Tein's Seedance 2.5 API (standard library only).

Written from Tein's API reference as copied in Sirio Berati's repo (docs/tein/api-reference.md,
7 Nov 2026). NOT yet tested against the live API from this project: check tein.ai/docs if a call
is refused. The key is read from the TEIN_API_KEY environment variable and never written to disk.

Spending rules kept from that repo (docs/rules.md, "Spending and sending"):
* draft first (480p); a final re-renders the same take for about 5.5x the draft cost;
* never queue anything that was not asked; a queued job cannot always be cancelled;
* billed seconds = reference seconds + output seconds, and never fewer than output x 1.67.
"""

from __future__ import annotations

import json
import mimetypes
import os
import time
import urllib.error
import urllib.request

API = "https://api.tein.ai/v1"
MODEL = "seedance-2-5"
RATIOS = ("21:9", "16:9", "4:3", "1:1", "3:4", "9:16", "adaptive")


class TeinError(RuntimeError):
    pass


def _key():
    k = os.environ.get("TEIN_API_KEY", "").strip()
    if not k:
        raise TeinError("TEIN_API_KEY is not set. Create a key at tein.ai (Dashboard > API keys) and export it.")
    return k


def _request(method, path, body=None, headers=None, raw=None, auth=True, timeout=120):
    h = {"Accept": "application/json", "User-Agent": "blockout-director/0.2"}
    if auth:
        h["Authorization"] = f"Bearer {_key()}"
    data = raw
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(API + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode("utf-8")
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        raise TeinError(f"{method} {path} -> HTTP {e.code}: {detail[:600]}") from None


def pricing():
    """Published prices for Seedance 2.5 (no key needed, spends nothing)."""
    return _request("GET", f"/pricing/models?model={MODEL}", auth=False)


def upload(path: str) -> str:
    """Upload a local file (raw bytes) and return its URL. API bodies are limited to about 6 MB."""
    size = os.path.getsize(path)
    if size > 6 * 1024 * 1024:
        raise TeinError(f"{os.path.basename(path)} is {size / 1e6:.1f} MB; the API body limit is about 6 MB. "
                        "Render the reference smaller (lower resolution percentage) or upload it through the MCP.")
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as fh:
        res = _request("POST", "/uploads", raw=fh.read(),
                       headers={"Content-Type": ctype, "X-Filename": os.path.basename(path)})
    url = res.get("url") or (res.get("uploads") or [{}])[0].get("url")
    if not url:
        raise TeinError(f"upload returned no url: {res}")
    return url


def build_request(prompt, reference_video=(), reference_image=(), duration=None, ratio="16:9", draft=True,
                  resolution=None, generate_audio=True, metadata=None, idempotency_key=None):
    if ratio not in RATIOS:
        raise TeinError(f"ratio must be one of {RATIOS}")
    body = {"model": MODEL, "prompt": prompt, "ratio": ratio, "output_format": "mp4",
            "generate_audio": bool(generate_audio)}
    if reference_video:
        body["reference_video"] = list(reference_video)
    if reference_image:
        body["reference_image"] = list(reference_image)
        body["pass_faces"] = True
    if duration is not None:
        d = int(round(duration))
        if not (4 <= d <= 30):
            raise TeinError("duration must be 4 to 30 whole seconds")
        body["duration"] = d
    if draft:
        body["draft"] = True  # NOT is_draft: an unknown field is silently ignored and billed at full price
    elif resolution:
        body["resolution"] = resolution
    if metadata:
        body["metadata"] = metadata
    if idempotency_key:
        body["idempotency_key"] = idempotency_key
    return body


def generate(body: dict) -> dict:
    """Submit a job (spends credits). Returns the job (id, status)."""
    return _request("POST", "/generate", body=body)


def finalize(draft_id: str, resolution="1080p") -> dict:
    """Re-render a finished draft at 1080p (or 4k). Spends credits; the take may change in small details."""
    return _request("POST", "/generate", body={"model": MODEL, "finalize": draft_id, "resolution": resolution})


def job(job_id: str) -> dict:
    return _request("GET", f"/jobs/{job_id}")


def cancel(job_id: str) -> dict:
    return _request("DELETE", f"/jobs/{job_id}")


def wait(job_id: str, every=10.0, timeout=1800.0, on_status=None) -> dict:
    t0 = time.time()
    while True:
        j = job(job_id)
        if on_status:
            on_status(j.get("status"))
        if j.get("status") in ("succeeded", "failed", "expired", "cancelled"):
            return j
        if time.time() - t0 > timeout:
            raise TeinError(f"job {job_id} still {j.get('status')} after {timeout:.0f} s")
        time.sleep(every)


def download(url: str, path: str) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "blockout-director/0.2"})
    with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
    return path


def billed_seconds(output_s: float, reference_s: float = 0.0) -> float:
    """Tein's billing rule for reference runs: input + output, never fewer than output x 1.67."""
    return max(reference_s + output_s, output_s * 1.67)


def estimate_cost(rate_per_second: float, output_s: float, reference_s: float = 0.0) -> float:
    """Cost in the rate's currency. Read the rate from pricing() or tein.ai/pricing; nothing is stored here."""
    return rate_per_second * billed_seconds(output_s, reference_s)

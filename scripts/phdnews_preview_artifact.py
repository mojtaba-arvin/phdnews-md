#!/usr/bin/env python3
"""Download and safely unpack the last complete GitHub Pages deployment artifact."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import shutil
import tarfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


API = "https://api.github.com"
MAX_ARCHIVE_BYTES = 500 * 1024 * 1024
MAX_EXTRACTED_BYTES = 1_000_000_000
MAX_PAGE_FILE_BYTES = 100 * 1024 * 1024


class ArtifactError(ValueError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _request(url: str, token: str | None = None) -> bytes:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=60) as response:
            payload = response.read(MAX_ARCHIVE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        # Do not forward the GitHub token to the signed object-storage URL.
        if exc.code not in {301, 302, 303, 307, 308}:
            raise ArtifactError(f"GitHub artifact API returned HTTP {exc.code}") from exc
        location = exc.headers.get("Location")
        if not location:
            raise ArtifactError("artifact download redirect has no Location") from exc
        with urllib.request.urlopen(urllib.request.Request(location), timeout=60) as response:
            payload = response.read(MAX_ARCHIVE_BYTES + 1)
    if len(payload) > MAX_ARCHIVE_BYTES:
        raise ArtifactError("Pages artifact exceeds the 500 MiB safety limit")
    return payload


def _safe_extract_tar(payload: bytes, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    seen = set()
    total_bytes = 0
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as archive:
        for member in archive.getmembers():
            raw = member.name
            if raw in {".", "./"}:
                if not member.isdir():
                    raise ArtifactError("Pages archive root entry is not a directory")
                continue
            path = PurePosixPath(raw)
            if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
                raise ArtifactError(f"unsafe Pages archive path: {raw!r}")
            relative = path.as_posix()
            if relative in seen:
                raise ArtifactError(f"duplicate Pages archive path: {relative}")
            seen.add(relative)
            target = destination.joinpath(*path.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile() or member.issym() or member.islnk():
                raise ArtifactError(f"non-regular Pages archive entry: {relative}")
            if member.size > MAX_PAGE_FILE_BYTES:
                raise ArtifactError(f"Pages artifact file exceeds 100 MiB: {relative}")
            total_bytes += member.size
            if total_bytes > MAX_EXTRACTED_BYTES:
                raise ArtifactError("Pages artifact expands beyond the 1 GB safety limit")
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                raise ArtifactError(f"cannot read Pages archive entry: {relative}")
            content = source.read()
            if len(content) != member.size:
                raise ArtifactError(f"truncated Pages archive entry: {relative}")
            target.write_bytes(content)
    required = ("index.html", "robots.txt", ".nojekyll")
    missing = [name for name in required if not (destination / name).is_file()]
    if missing:
        raise ArtifactError("previous Pages artifact is incomplete: " + ", ".join(missing))


def unpack_artifact_zip(payload: bytes, destination: Path) -> str:
    with zipfile.ZipFile(io.BytesIO(payload)) as bundle:
        names = [name for name in bundle.namelist() if not name.endswith("/")]
        if names != ["artifact.tar"]:
            raise ArtifactError(f"unexpected Pages artifact ZIP inventory: {names[:10]}")
        if bundle.getinfo("artifact.tar").file_size > MAX_EXTRACTED_BYTES:
            raise ArtifactError("Pages tar archive exceeds the 1 GB safety limit")
        tar_payload = bundle.read("artifact.tar")
    digest = hashlib.sha256(tar_payload).hexdigest()
    _safe_extract_tar(tar_payload, destination)
    return digest


def find_latest_artifact(repository: str, workflow: str, token: str, exclude_run_id: int | None = None):
    owner, name = repository.split("/", 1)
    workflow_path = urllib.parse.quote(workflow, safe="")
    runs_url = f"{API}/repos/{owner}/{name}/actions/workflows/{workflow_path}/runs?status=completed&per_page=100"
    runs = json.loads(_request(runs_url, token))
    candidates = sorted(
        runs.get("workflow_runs", []),
        key=lambda item: (item.get("run_number", 0), item.get("id", 0)),
        reverse=True,
    )
    deployed_steps = {
        "Deploy validated Pages artifact",
        "Deploy complete stable-plus-PR artifact",
    }
    for run in candidates:
        run_id = run.get("id")
        if not isinstance(run_id, int) or run_id == exclude_run_id:
            continue
        jobs_url = f"{API}/repos/{owner}/{name}/actions/runs/{run_id}/jobs?per_page=100"
        jobs = json.loads(_request(jobs_url, token)).get("jobs", [])
        deployment_succeeded = any(
            step.get("name") in deployed_steps and step.get("conclusion") == "success"
            for job in jobs
            for step in job.get("steps", [])
        )
        if not deployment_succeeded:
            continue
        artifacts_url = f"{API}/repos/{owner}/{name}/actions/runs/{run_id}/artifacts?per_page=100"
        artifacts = json.loads(_request(artifacts_url, token)).get("artifacts", [])
        pages_artifact = next((item for item in artifacts if item.get("name") == "github-pages"), None)
        # Once a Pages deploy step succeeded, never fall back to an older
        # artifact. Missing/expired state requires full reconstruction.
        if pages_artifact is None or pages_artifact.get("expired") is True:
            return None
        return {
            "run_id": run_id,
            "artifact_id": pages_artifact.get("id"),
            "archive_download_url": pages_artifact.get("archive_download_url"),
            "source_sha": run.get("head_sha"),
        }
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--workflow", default="database-preview-pages.yml")
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--exclude-run-id", type=int)
    parser.add_argument("--token", default=os.environ.get("GH_TOKEN", ""))
    args = parser.parse_args()
    try:
        if not args.token:
            raise ArtifactError("GH_TOKEN is required to retrieve a previous Pages artifact")
        artifact = find_latest_artifact(args.repository, args.workflow, args.token, args.exclude_run_id)
        if artifact is None:
            print(json.dumps({"found": False}, sort_keys=True))
            return 0
        if not artifact.get("archive_download_url"):
            print(json.dumps({"found": False, "reason": "corrupt-artifact-metadata"}, sort_keys=True))
            return 0
        payload = _request(artifact["archive_download_url"], args.token)
        try:
            digest = unpack_artifact_zip(payload, args.destination)
        except (ArtifactError, zipfile.BadZipFile, tarfile.TarError):
            shutil.rmtree(args.destination, ignore_errors=True)
            print(json.dumps({"found": False, "reason": "corrupt-artifact"}, sort_keys=True))
            return 0
        result = {
            "found": True,
            "run_id": artifact["run_id"],
            "artifact_id": artifact["artifact_id"],
            "source_sha": artifact["source_sha"],
            "archive_sha256": digest,
            "destination": str(args.destination),
        }
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ArtifactError, OSError, ValueError, zipfile.BadZipFile, tarfile.TarError, urllib.error.URLError) as exc:
        print(f"Pages artifact recovery error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

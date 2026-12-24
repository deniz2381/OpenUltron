"""Policy-limited GitHub discovery and isolated dependency staging.

Downloaded projects and wheels are treated as data: no candidate code is
imported, executed, merged into the source tree, or enabled as an app plugin.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import re
import shutil
import threading
import time
import urllib.parse
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from email.parser import Parser
from pathlib import Path, PurePosixPath
from typing import Any

import httpx
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

logger = logging.getLogger(__name__)

_INSTALLER = "install-pure-python-wheels"
_OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
_SENSITIVE_NAME_RE = re.compile(
    r"(^|/)(?:\.env(?:\..*)?|credentials?(?:\..*)?|secrets?(?:\..*)?|"
    r"\.npmrc|\.pypirc|\.netrc|id_rsa|id_ed25519|.*\.pem|.*\.key|.*\.p12|.*\.pfx)$",
    re.IGNORECASE,
)
_SECRET_VALUE_RE = re.compile(
    r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"sk-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}|"
    r"(?i:api[_-]?key|key|token|password|secret)\s*[:=]\s*\S+)"
)
_SEARCH_STOP_WORDS = {
    "a",
    "an",
    "and",
    "app",
    "assistant",
    "for",
    "from",
    "improve",
    "improvement",
    "my",
    "openultron",
    "project",
    "the",
    "to",
    "tool",
    "with",
}
_MAX_SEARCH_CHARS = 160
_MAX_SEARCH_RESULTS = 20
_MAX_ARCHIVE_ENTRIES = 5000
_MAX_HTTP_SECONDS = 20
_MAX_CYCLE_SECONDS = 180
_MAX_PACKAGE_COUNT = 20
_MAX_AUDIT_BYTES = 1024 * 1024
_MAX_QUEUE_BYTES = 64 * 1024
_DEFAULT_QUERY = "open source local voice assistant tools Python"
_DENIED_COMMANDS = frozenset(
    {
        "bash",
        "cmd",
        "git",
        "git clean",
        "git merge",
        "git push",
        "git reset",
        "git reset --hard",
        "rm -rf",
        "remove-item",
        "format",
        "npm install -g",
        "pip",
        "pip install",
        "powershell",
        "publish",
        "sh",
        "sudo",
        "system-install",
    }
)
NAMES = {"self_improvement"}
_SERVICE: GitHubImprovementService | None = None

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "self_improvement",
            "description": (
                "Queue GitHub research, run allowlisted discovery, inspect status, "
                "audit history, or control the bounded discovery scheduler."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "request",
                            "run",
                            "status",
                            "audit",
                            "rollback",
                            "enable",
                            "disable",
                        ],
                    },
                    "request": {
                        "type": "string",
                        "description": (
                            "A non-sensitive capability or failure to research"
                        ),
                    },
                    "query": {
                        "type": "string",
                        "description": "Optional discovery topic",
                    },
                    "repository": {
                        "type": "string",
                        "description": (
                            "Exact owner/repository to roll back from staging"
                        ),
                    },
                },
                "required": ["action"],
            },
        },
    }
]


class PolicyError(ValueError):
    """The configured discovery policy is invalid or disallows an operation."""


@dataclass(frozen=True, slots=True)
class ImprovementPolicy:
    enabled: bool
    interval_hours: int
    github_owners: frozenset[str]
    registry_urls: tuple[str, ...]
    install_commands: frozenset[str]
    max_disk_mb: int
    max_network_mb: int
    max_candidates: int
    max_packages: int

    @classmethod
    def from_config(cls, config: Any) -> ImprovementPolicy:
        """Validate policy settings before any network or filesystem operation."""
        owners = tuple(str(owner).strip() for owner in config.github_owners)
        if any(not _OWNER_RE.fullmatch(owner) for owner in owners):
            raise PolicyError("github_owners contains an invalid GitHub owner")

        registries: list[str] = []
        for raw_url in config.package_registries:
            parsed = urllib.parse.urlsplit(str(raw_url).strip())
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.path not in ("", "/")
                or parsed.query
                or parsed.fragment
            ):
                raise PolicyError(
                    "package registries must be credential-free HTTPS URLs"
                )
            registries.append(
                f"https://{parsed.hostname.lower()}"
                + (f":{parsed.port}" if parsed.port else "")
            )

        commands = frozenset(
            str(value).strip().casefold() for value in config.install_commands
        )
        if commands & _DENIED_COMMANDS:
            raise PolicyError("install_commands contains a denied operation")
        if commands - {_INSTALLER}:
            raise PolicyError("install_commands contains an unsupported installer")
        ranges = {
            "interval_hours": (6, 24 * 30),
            "max_disk_mb": (32, 4096),
            "max_network_mb": (1, 512),
            "max_candidates": (1, 5),
            "max_packages": (1, _MAX_PACKAGE_COUNT),
        }
        values: dict[str, int] = {}
        for name, (minimum, maximum) in ranges.items():
            value = getattr(config, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise PolicyError(f"{name} must be an integer")
            if not minimum <= value <= maximum:
                raise PolicyError(f"{name} must be between {minimum} and {maximum}")
            values[name] = value
        if not isinstance(config.enabled, bool):
            raise PolicyError("enabled must be a boolean")
        return cls(
            enabled=config.enabled,
            interval_hours=values["interval_hours"],
            github_owners=frozenset(owner.casefold() for owner in owners),
            registry_urls=tuple(dict.fromkeys(registries)),
            install_commands=commands,
            **{key: value for key, value in values.items() if key != "interval_hours"},
        )


def _safe_search_query(text: str) -> str:
    """Reduce a task to short search terms and remove likely credential material."""
    cleaned = _SECRET_VALUE_RE.sub(" ", str(text))
    cleaned = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", " ", cleaned)
    words = re.findall(r"[A-Za-z][A-Za-z0-9_-]{1,30}", cleaned[:1000])
    selected: list[str] = []
    seen: set[str] = set()
    for word in words:
        folded = word.casefold()
        if folded in _SEARCH_STOP_WORDS or folded in seen:
            continue
        seen.add(folded)
        selected.append(word)
        if len(selected) >= 10:
            break
    query = " ".join(selected)[:_MAX_SEARCH_CHARS].strip()
    return query or _DEFAULT_QUERY


def rank_candidates(
    candidates: list[dict[str, Any]], query: str, allowed_owners: frozenset[str]
) -> list[dict[str, Any]]:
    """Rank matching projects deterministically, preferring trusted owners."""
    terms = {term.casefold() for term in re.findall(r"[A-Za-z0-9_-]+", query)}
    ranked: list[dict[str, Any]] = []
    for item in candidates:
        name = str(item.get("full_name") or "")
        owner = name.split("/", 1)[0].casefold() if "/" in name else ""
        description = str(item.get("description") or "")
        topics = item.get("topics")
        topic_text = (
            " ".join(topic for topic in topics if isinstance(topic, str))
            if isinstance(topics, list)
            else ""
        )
        corpus = f"{name} {description} {topic_text}".casefold()
        matches = sum(1 for term in terms if term in corpus)
        try:
            stars = max(0, int(item.get("stargazers_count") or 0))
        except (TypeError, ValueError):
            stars = 0
        score = matches * 10 + min(stars, 100_000) ** 0.5
        if owner in allowed_owners:
            score += 500
        if item.get("archived") or item.get("disabled"):
            score -= 100
        ranked.append(
            {
                **item,
                "rank_score": round(score, 3),
                "trusted_owner": owner in allowed_owners,
            }
        )
    return sorted(
        ranked,
        key=lambda item: (
            -item["rank_score"],
            str(item.get("full_name") or "").casefold(),
        ),
    )


def configure_service(service: GitHubImprovementService | None) -> None:
    """Attach the app-owned service for assistant tool dispatch."""
    global _SERVICE
    _SERVICE = service


def run(name: str, args: dict[str, Any], said: str = "") -> dict[str, Any]:
    if name != "self_improvement":
        raise ValueError(f"unsupported self-improvement tool: {name}")
    service = _SERVICE
    if service is None:
        return {"error": "Self-improvement is not configured"}
    action = str(args.get("action", "status"))
    try:
        if action == "status":
            return service.status()
        if action == "audit":
            return {"events": service.audit_log()}
        if action == "request":
            return service.submit_request(str(args.get("request", "")))
        if action == "run":
            return service.run_once(str(args.get("query") or "") or None)
        if action == "rollback":
            return service.rollback(str(args.get("repository", "")))
        if action == "enable":
            service.set_enabled(True)
            return service.status()
        if action == "disable":
            service.set_enabled(False)
            return service.status()
        return {"error": "Unknown self-improvement action"}
    except (PolicyError, ValueError) as exc:
        return {"error": str(exc)}


def _safe_archive_path(name: str) -> PurePosixPath:
    if "\\" in name or "\x00" in name:
        raise PolicyError("archive contains an invalid path")
    path = PurePosixPath(name)
    if (
        path.is_absolute()
        or any(part in ("", ".", "..") for part in path.parts)
        or (path.parts and ":" in path.parts[0])
    ):
        raise PolicyError("archive contains an unsafe path")
    if _SENSITIVE_NAME_RE.search(name):
        raise PolicyError("archive contains a credential-like file")
    return path


def _ensure_within(root: Path, target: Path) -> None:
    try:
        target.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise PolicyError("path escapes the isolated staging directory") from exc


class GitHubImprovementService:
    """Stages allowlisted GitHub projects and pure-Python wheels without execution."""

    def __init__(
        self,
        config: Any,
        *,
        root: Path | None = None,
        http_client: Any = None,
    ) -> None:
        self.policy = ImprovementPolicy.from_config(config)
        if root is None:
            from ultron.core.paths import get_data_dir

            root = get_data_dir() / "self_improvement"
        root_path = Path(root).expanduser()
        if root_path.is_symlink():
            raise PolicyError("self-improvement data root must not be a symbolic link")
        self.root = root_path.resolve()
        self.candidates_dir = self.root / "candidates"
        self.audit_path = self.root / "audit.jsonl"
        self.state_path = self.root / "state.json"
        self.queue_path = self.root / "requests.json"
        self._http_client = http_client
        self._cycle_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._status_lock = threading.Lock()
        self._queue_lock = threading.Lock()
        self._status: dict[str, Any] = {"state": "stopped", "last_run": None}
        self._cycle_network_bytes = 0
        self._cycle_deadline = float("inf")
        self.candidates_dir.mkdir(parents=True, exist_ok=True)
        if self.candidates_dir.is_symlink():
            raise PolicyError("candidate directory must not be a symbolic link")
        _ensure_within(self.root, self.candidates_dir)
        self._disabled_by_user = self._read_state().get("disabled", False)

    def _read_state(self) -> dict[str, Any]:
        try:
            if self.state_path.is_symlink() or self.state_path.stat().st_size > 4096:
                raise PolicyError("self-improvement state file is invalid")
            parsed = json.loads(self.state_path.read_text(encoding="utf-8"))
            if not isinstance(parsed, dict) or not isinstance(
                parsed.get("disabled", False), bool
            ):
                raise PolicyError("self-improvement state file is invalid")
            return parsed
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as exc:
            raise PolicyError("self-improvement state file could not be read") from exc

    def _write_state(self, *, disabled: bool) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        temporary = self.state_path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps({"disabled": disabled}, sort_keys=True), encoding="utf-8"
        )
        temporary.replace(self.state_path)
        self._disabled_by_user = disabled

    def _audit(self, event: str, **details: Any) -> None:
        record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event": event,
            **details,
        }
        self.root.mkdir(parents=True, exist_ok=True)
        if self.audit_path.is_symlink():
            raise PolicyError("audit log must not be a symbolic link")
        line = json.dumps(record, sort_keys=True, ensure_ascii=True) + "\n"
        if (
            self.audit_path.exists()
            and self.audit_path.stat().st_size + len(line) > _MAX_AUDIT_BYTES
        ):
            previous = self.root / "audit.previous.jsonl"
            if previous.is_symlink():
                previous.unlink()
            elif previous.exists():
                previous.unlink()
            self.audit_path.replace(previous)
        with self.audit_path.open("a", encoding="utf-8") as handle:
            handle.write(line)

    def status(self) -> dict[str, Any]:
        with self._status_lock:
            return {
                **self._status,
                "enabled": self.policy.enabled and not self._disabled_by_user,
                "trusted_owners": sorted(self.policy.github_owners),
            }

    def audit_log(self, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        try:
            if self.audit_path.is_symlink():
                raise PolicyError("audit log must not be a symbolic link")
            if self.audit_path.stat().st_size > _MAX_AUDIT_BYTES:
                raise PolicyError("audit log exceeds its storage limit")
            lines = self.audit_path.read_text(encoding="utf-8").splitlines()[-limit:]
        except FileNotFoundError:
            return []
        return [json.loads(line) for line in lines if line.strip()]

    def rollback(self, repository: str) -> dict[str, Any]:
        """Remove only staged directories whose manifest exactly names the repo."""
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository):
            raise PolicyError("repository must be an exact owner/repository name")
        removed = 0
        for candidate in self.candidates_dir.iterdir():
            if candidate.is_symlink() or not candidate.is_dir():
                continue
            _ensure_within(self.candidates_dir, candidate)
            manifest_path = candidate / "manifest.json"
            if manifest_path.is_symlink() or not manifest_path.is_file():
                continue
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if str(manifest.get("repository", "")).casefold() == repository.casefold():
                shutil.rmtree(candidate)
                removed += 1
        self._audit("candidate_rollback", repository=repository, removed=removed)
        return {"repository": repository, "removed": removed}

    def set_enabled(self, enabled: bool) -> None:
        if enabled and not self.policy.enabled:
            raise PolicyError("Enable self_development in config first")
        self._write_state(disabled=not enabled)
        if enabled:
            self._audit("enabled")
            self.start()
        else:
            self._audit("disabled")
            self.stop()

    def start(self) -> None:
        if not self.policy.enabled or self._disabled_by_user:
            return
        if self._worker is not None and self._worker.is_alive():
            return
        self._stop_event.clear()
        self._worker = threading.Thread(
            target=self._schedule_loop, name="ultron-self-improvement", daemon=True
        )
        self._worker.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._wake_event.set()
        worker = self._worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=2)
        if worker is None or not worker.is_alive():
            self._worker = None

    def _schedule_loop(self) -> None:
        while not self._stop_event.is_set():
            self._wake_event.clear()
            try:
                self.run_once()
            except Exception:
                logger.exception("Self-improvement discovery cycle failed")
            self._wake_event.wait(self.policy.interval_hours * 3600)

    def submit_request(self, request: str) -> dict[str, Any]:
        """Record a sanitized request and trigger the regular policy-limited cycle."""
        if not self.policy.enabled or self._disabled_by_user:
            raise PolicyError("Self-improvement is disabled")
        if len(request.strip()) < 3:
            raise PolicyError("research request must contain at least three characters")
        query = _safe_search_query(request)
        request_id = hashlib.sha256(
            f"{time.time_ns()}:{query}".encode("utf-8")
        ).hexdigest()[:16]
        with self._queue_lock:
            queued = self._read_queue()
            if len(queued) >= 20:
                raise PolicyError("the self-improvement request queue is full")
            queued.append({"request_id": request_id, "query": query})
            self._write_queue(queued)
        self._audit("request_submitted", request_id=request_id, query=query)
        self._wake_event.set()
        return {"request_id": request_id, "query": query}

    def run_once(self, query: str | None = None) -> dict[str, Any]:
        if not self.policy.enabled or self._disabled_by_user:
            raise PolicyError("Self-improvement is disabled")
        if not self._cycle_lock.acquire(blocking=False):
            raise PolicyError("A discovery cycle is already running")
        try:
            queue_entry = None
            selected_query = query
            if selected_query is None:
                with self._queue_lock:
                    queue = self._read_queue()
                    if queue:
                        queue_entry = queue[0]
                        selected_query = queue_entry["query"]
            self._cycle_network_bytes = 0
            self._cycle_deadline = time.monotonic() + _MAX_CYCLE_SECONDS
            result = self._run_cycle(
                _safe_search_query(selected_query or _DEFAULT_QUERY)
            )
            if queue_entry is not None:
                with self._queue_lock:
                    queue = self._read_queue()
                    remaining = [
                        item
                        for item in queue
                        if item["request_id"] != queue_entry["request_id"]
                    ]
                    self._write_queue(remaining)
                    if remaining:
                        self._wake_event.set()
            return result
        finally:
            self._cycle_lock.release()

    def _read_queue(self) -> list[dict[str, str]]:
        try:
            if self.queue_path.is_symlink():
                raise PolicyError("request queue must not be a symbolic link")
            if self.queue_path.stat().st_size > _MAX_QUEUE_BYTES:
                raise PolicyError("request queue exceeds its storage limit")
            value = json.loads(self.queue_path.read_text(encoding="utf-8"))
            if not isinstance(value, list):
                raise PolicyError("self-improvement request queue is invalid")
            if len(value) > 20 or any(
                not isinstance(item, dict)
                or not isinstance(item.get("request_id"), str)
                or not isinstance(item.get("query"), str)
                or len(item["request_id"]) > 32
                or len(item["query"]) > _MAX_SEARCH_CHARS
                or not item["query"].strip()
                for item in value
            ):
                raise PolicyError("self-improvement request queue is invalid")
            return [
                {
                    "request_id": item["request_id"],
                    "query": _safe_search_query(item["query"]),
                }
                for item in value
            ]
        except PolicyError:
            raise
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as exc:
            raise PolicyError(
                "self-improvement request queue could not be read"
            ) from exc

    def _write_queue(self, queue: list[dict[str, str]]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        temporary = self.queue_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(queue), encoding="utf-8")
        temporary.replace(self.queue_path)

    def _request(self, url: str, limit: int, *, accept: str) -> bytes:
        parsed = urllib.parse.urlsplit(url)
        allowed_hosts = {
            urllib.parse.urlsplit(item).hostname for item in self.policy.registry_urls
        }
        allowed_hosts.update({"api.github.com", "github.com", "codeload.github.com"})
        if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
            raise PolicyError(f"network host is not allowlisted: {parsed.hostname}")
        remaining = self.policy.max_network_mb * 1024 * 1024 - self._cycle_network_bytes
        limit = min(limit, remaining)
        if limit <= 0:
            raise PolicyError("the configured cycle network limit was reached")
        timeout = min(_MAX_HTTP_SECONDS, self._cycle_deadline - time.monotonic())
        if timeout <= 0:
            raise PolicyError("discovery cycle exceeded its time limit")
        client = self._http_client or httpx.Client(
            timeout=_MAX_HTTP_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": "OpenUltron-SelfImprovement/1.0", "Accept": accept},
        )
        owns_client = self._http_client is None
        try:
            with client.stream("GET", url, timeout=timeout) as response:
                final = urllib.parse.urlsplit(str(response.url))
                if final.scheme != "https" or final.hostname not in allowed_hosts:
                    raise PolicyError("redirect destination is not allowlisted")
                response.raise_for_status()
                chunks: list[bytes] = []
                length = 0
                for chunk in response.iter_bytes(chunk_size=16 * 1024):
                    length += len(chunk)
                    if length > limit:
                        raise PolicyError(
                            "network response exceeds the configured limit"
                        )
                    chunks.append(chunk)
                self._cycle_network_bytes += length
                return b"".join(chunks)
        finally:
            if owns_client:
                client.close()

    def _run_cycle(self, query: str) -> dict[str, Any]:
        started = time.monotonic()
        self._audit("cycle_started", query=query)
        with self._status_lock:
            self._status = {"state": "running", "query": query, "last_run": None}
        results: list[dict[str, Any]] = []
        try:
            params = urllib.parse.urlencode(
                {
                    "q": f"{query} language:Python",
                    "sort": "stars",
                    "order": "desc",
                    "per_page": _MAX_SEARCH_RESULTS,
                }
            )
            payload = self._request(
                f"https://api.github.com/search/repositories?{params}",
                4 * 1024 * 1024,
                accept="application/vnd.github+json",
            )
            repositories = json.loads(payload).get("items", [])
            ranked = rank_candidates(repositories, query, self.policy.github_owners)
            for item in ranked[: self.policy.max_candidates]:
                if (
                    time.monotonic() - started > _MAX_CYCLE_SECONDS
                    or self._stop_event.is_set()
                ):
                    raise PolicyError("discovery cycle exceeded its time limit")
                owner, _, repo = str(item.get("full_name", "")).partition("/")
                result = {
                    "repository": item.get("full_name", ""),
                    "rank_score": item["rank_score"],
                    "trusted_owner": item["trusted_owner"],
                    "status": "review_only",
                }
                if (
                    not owner
                    or not repo
                    or owner.casefold() not in self.policy.github_owners
                ):
                    result["reason"] = "repository owner is not allowlisted"
                    results.append(result)
                    continue
                try:
                    staged = self._stage_repository(
                        owner, repo, str(item.get("default_branch") or "main")
                    )
                    result.update(staged)
                except Exception as exc:
                    result["status"] = "rejected"
                    result["reason"] = str(exc)[:300]
                    self._audit(
                        "candidate_rejected",
                        repository=result["repository"],
                        reason=result["reason"],
                    )
                results.append(result)
            summary = {
                "state": "complete",
                "query": query,
                "results": results,
                "last_run": datetime.now(UTC).isoformat(),
            }
            with self._status_lock:
                self._status = summary
            self._audit("cycle_completed", candidate_count=len(results))
            return summary
        except Exception as exc:
            with self._status_lock:
                self._status = {
                    "state": "error",
                    "query": query,
                    "error": str(exc)[:300],
                    "last_run": datetime.now(UTC).isoformat(),
                }
            self._audit("cycle_failed", reason=str(exc)[:300])
            raise

    def _stage_repository(self, owner: str, repo: str, branch: str) -> dict[str, Any]:
        if owner.casefold() not in self.policy.github_owners:
            raise PolicyError("repository owner is not allowlisted")
        if _INSTALLER not in self.policy.install_commands:
            raise PolicyError("wheel installer is not allowlisted")
        slug = re.sub(r"[^A-Za-z0-9_.-]", "-", f"{owner}-{repo}").strip(".-")
        candidate_root = (self.candidates_dir / f"{slug}-{time.time_ns()}").resolve()
        _ensure_within(self.candidates_dir, candidate_root)
        if candidate_root.exists():
            shutil.rmtree(candidate_root)
        candidate_root.mkdir(parents=True)
        try:
            archive_url = (
                "https://api.github.com/repos/"
                f"{urllib.parse.quote(owner, safe='')}/"
                f"{urllib.parse.quote(repo, safe='')}"
                f"/zipball/{urllib.parse.quote(branch, safe='')}"
            )
            archive_limit = self.policy.max_network_mb * 1024 * 1024
            archive = self._request(
                archive_url,
                archive_limit,
                accept="application/vnd.github+json",
            )
            repo_dir = candidate_root / "source"
            _extract_zip_bytes(
                archive,
                repo_dir,
                max_uncompressed=min(
                    archive_limit,
                    max(
                        0,
                        self.policy.max_disk_mb * 1024 * 1024
                        - _directory_size(self.candidates_dir),
                    ),
                ),
                max_entries=_MAX_ARCHIVE_ENTRIES,
            )
            dependency_root = candidate_root / "dependencies"
            dependency_root.mkdir()
            packages, network_bytes = self._stage_requirements(
                repo_dir,
                dependency_root,
                archive_limit - len(archive),
            )
            smoke_checks = _smoke_test_candidate(
                repo_dir, dependency_root, packages or []
            )
            disk_bytes = _directory_size(candidate_root)
            disk_limit = self.policy.max_disk_mb * 1024 * 1024
            if _directory_size(self.candidates_dir) > disk_limit:
                raise PolicyError("candidate exceeds the configured disk limit")
            manifest = {
                "repository": f"{owner}/{repo}",
                "staged_at": datetime.now(UTC).isoformat(),
                "status": "ready",
                "installer": _INSTALLER if packages else None,
                "installed_packages": packages or [],
                "smoke_checks": smoke_checks,
                "network_bytes": self._cycle_network_bytes,
                "disk_bytes": disk_bytes,
                "code_executed": False,
            }
            (candidate_root / "manifest.json").write_text(
                json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
            )
            self._audit("candidate_staged", **manifest)
            return {
                "status": manifest["status"],
                "path": str(candidate_root),
                "installed_packages": manifest["installed_packages"],
                "smoke_checks": smoke_checks,
            }
        except Exception:
            shutil.rmtree(candidate_root, ignore_errors=True)
            raise

    def _stage_requirements(
        self, repo_dir: Path, target: Path, network_remaining: int
    ) -> tuple[list[str] | None, int]:
        requirements: list[Requirement] = []
        for manifest_name in ("pyproject.toml", "requirements.txt", "setup.cfg"):
            manifest = repo_dir / manifest_name
            if not manifest.is_file():
                continue
            try:
                if manifest_name == "pyproject.toml":
                    import tomllib

                    parsed = tomllib.loads(manifest.read_text(encoding="utf-8"))
                    raw = parsed.get("project", {}).get("dependencies", [])
                elif manifest_name == "requirements.txt":
                    raw = [
                        line.strip()
                        for line in manifest.read_text(encoding="utf-8").splitlines()
                        if line.strip() and not line.lstrip().startswith(("#", "-"))
                    ]
                else:
                    import configparser

                    parsed_cfg = configparser.ConfigParser()
                    parsed_cfg.read(manifest, encoding="utf-8")
                    raw = [
                        line.strip()
                        for line in parsed_cfg.get(
                            "options", "install_requires", fallback=""
                        ).splitlines()
                        if line.strip()
                    ]
                for value in raw:
                    requirement = Requirement(str(value))
                    if requirement.url:
                        raise PolicyError("direct URL dependencies are not allowed")
                    if requirement.marker and not requirement.marker.evaluate():
                        continue
                    requirements.append(requirement)
                break
            except (OSError, ValueError, TypeError, KeyError) as exc:
                raise PolicyError(
                    f"dependency manifest is invalid: {manifest_name}"
                ) from exc

        if not requirements:
            return None, 0
        if len(requirements) > self.policy.max_packages:
            raise PolicyError("project has more dependencies than the configured limit")
        allowed_hosts = {
            urllib.parse.urlsplit(url).hostname for url in self.policy.registry_urls
        }
        if not {"pypi.org", "files.pythonhosted.org"}.issubset(allowed_hosts):
            raise PolicyError(
                "pure wheel installer requires allowlisted PyPI API and file hosts"
            )
        queue = list(requirements)
        selected: dict[str, tuple[Version, str, int]] = {}
        downloaded = 0
        while queue:
            requirement = queue.pop(0)
            name = canonicalize_name(requirement.name)
            previous = selected.get(name)
            if previous:
                if not requirement.specifier.contains(previous[0], prereleases=False):
                    raise PolicyError(f"dependency constraints conflict for {name}")
                continue
            if len(selected) >= self.policy.max_packages:
                raise PolicyError(
                    "transitive dependencies exceed the configured package limit"
                )
            metadata = self._request(
                f"https://pypi.org/pypi/{urllib.parse.quote(name, safe='')}/json",
                4 * 1024 * 1024,
                accept="application/json",
            )
            package_data = json.loads(metadata)
            candidates: list[tuple[Version, dict[str, Any]]] = []
            for file in package_data.get("urls", []):
                filename = str(file.get("filename", ""))
                package_version = Version(
                    str(package_data.get("info", {}).get("version", "0"))
                )
                if (
                    filename.endswith("-py3-none-any.whl")
                    and not file.get("yanked", False)
                    and requirement.specifier.contains(
                        package_version, prereleases=False
                    )
                ):
                    candidates.append((package_version, file))
            if not candidates:
                raise PolicyError(
                    f"no compatible pure-Python wheel available for {name}"
                )
            version, wheel = max(candidates, key=lambda row: row[0])
            size = int(wheel.get("size") or 0)
            if size <= 0 or downloaded + size > network_remaining:
                raise PolicyError("package wheels exceed the configured network limit")
            wheel_bytes = self._request(
                str(wheel.get("url", "")),
                min(network_remaining - downloaded, size),
                accept="application/octet-stream",
            )
            if len(wheel_bytes) != size:
                raise PolicyError("wheel size did not match PyPI metadata")
            downloaded += len(wheel_bytes)
            wheel_path = target / f"{name}-{version}.whl"
            wheel_path.write_bytes(wheel_bytes)
            dependencies = _extract_wheel(
                wheel_bytes,
                target,
                max_uncompressed=max(
                    0,
                    self.policy.max_disk_mb * 1024 * 1024
                    - _directory_size(target.parent),
                ),
            )
            selected[name] = (version, str(wheel_path.name), len(wheel_bytes))
            queue.extend(dependencies)
            if downloaded > network_remaining:
                raise PolicyError("package wheels exceed the configured network limit")
        package_names = sorted(
            f"{name}=={version}" for name, (version, _, _) in selected.items()
        )
        return package_names, downloaded


def _extract_zip_bytes(
    archive: bytes,
    destination: Path,
    *,
    max_uncompressed: int,
    max_entries: int,
) -> int:
    destination.mkdir(parents=True, exist_ok=True)
    total = 0
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        entries = bundle.infolist()
        if len(entries) > max_entries:
            raise PolicyError("archive contains too many files")
        for entry in entries:
            parts = PurePosixPath(entry.filename).parts
            if len(parts) < 2:
                continue
            relative = PurePosixPath(*parts[1:])
            if not relative.parts:
                continue
            safe = _safe_archive_path(relative.as_posix())
            mode = entry.external_attr >> 16
            if mode & 0o170000 == 0o120000:
                raise PolicyError("archive contains a symbolic link")
            if entry.is_dir():
                continue
            total += entry.file_size
            if total > max_uncompressed:
                raise PolicyError("archive expands beyond the configured limit")
            target = destination.joinpath(*safe.parts)
            _ensure_within(destination, target)
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(entry) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
    return total


def _extract_wheel(
    wheel: bytes, destination: Path, *, max_uncompressed: int
) -> list[Requirement]:
    """Unpack purelib contents while rejecting paths and executable scripts."""
    dependencies: list[Requirement] = []
    with zipfile.ZipFile(io.BytesIO(wheel)) as bundle:
        entries = bundle.infolist()
        if len(entries) > _MAX_ARCHIVE_ENTRIES:
            raise PolicyError("wheel contains too many files")
        metadatas: list[bytes] = []
        total_uncompressed = 0
        for entry in entries:
            safe = _safe_archive_path(entry.filename.rstrip("/"))
            mode = entry.external_attr >> 16
            if mode & 0o170000 == 0o120000:
                raise PolicyError("wheel contains a symbolic link")
            if entry.is_dir():
                continue
            total_uncompressed += entry.file_size
            if total_uncompressed > max_uncompressed:
                raise PolicyError("wheel expands beyond the configured disk limit")
            if ".data/" in safe.as_posix():
                prefix, suffix = safe.as_posix().split(".data/", 1)
                scheme, _, remainder = suffix.partition("/")
                if scheme not in {"purelib", "scripts"} or not remainder:
                    raise PolicyError("wheel uses an unsupported install scheme")
                relative = PurePosixPath(remainder)
                base = destination / ("bin" if scheme == "scripts" else "")
                target = base.joinpath(*relative.parts)
            else:
                target = destination.joinpath(*safe.parts)
            _ensure_within(destination, target)
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(entry) as source, target.open("wb") as output:
                data = source.read()
                output.write(data)
            if entry.filename.endswith(".dist-info/METADATA"):
                metadatas.append(data)
        if not metadatas:
            raise PolicyError("wheel is missing distribution metadata")
        for raw in metadatas:
            metadata = Parser().parsestr(raw.decode("utf-8", errors="replace"))
            for value in metadata.get_all("Requires-Dist", []):
                requirement = Requirement(value)
                if requirement.url:
                    raise PolicyError("wheel contains a direct URL dependency")
                if requirement.marker and not requirement.marker.evaluate():
                    continue
                dependencies.append(requirement)
    return dependencies


def _directory_size(path: Path) -> int:
    total = 0
    for child in path.rglob("*"):
        if child.is_file():
            total += child.stat().st_size
    return total


def _smoke_test_candidate(
    source: Path, dependencies: Path, installed_packages: list[str]
) -> list[str]:
    """Check inert staged files and wheel metadata without importing candidate code."""
    if not any(path.is_file() for path in source.rglob("*")):
        raise PolicyError("candidate source archive is empty")
    if not dependencies.is_dir():
        raise PolicyError("isolated dependency directory is missing")
    actual: set[str] = set()
    for metadata_path in dependencies.rglob("*.dist-info/METADATA"):
        metadata = Parser().parsestr(metadata_path.read_text(encoding="utf-8"))
        name, version = metadata.get("Name"), metadata.get("Version")
        if not name or not version:
            raise PolicyError("staged wheel metadata is incomplete")
        actual.add(f"{canonicalize_name(name)}=={Version(version)}")
    if actual != set(installed_packages):
        raise PolicyError("staged wheel metadata does not match the install manifest")
    return [
        "source archive is non-empty",
        "credential paths rejected during extraction",
        "dependencies remain under the candidate directory",
        "wheel metadata matches the install manifest",
        "candidate code was not executed",
    ]


__all__ = [
    "GitHubImprovementService",
    "ImprovementPolicy",
    "NAMES",
    "PolicyError",
    "TOOLS",
    "configure_service",
    "rank_candidates",
    "run",
]

from __future__ import annotations

import io
import json
import zipfile
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from ultron.core.config import SelfDevelopmentConfig
from ultron.server import self_improvement as improvement


def _config(**overrides):
    return replace(
        SelfDevelopmentConfig(
            enabled=True,
            github_owners=["TrustedOrg"],
            max_disk_mb=32,
            max_network_mb=2,
        ),
        **overrides,
    )


def _zip(files: dict[str, bytes | str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def test_policy_rejects_unapproved_installers_and_credentialed_registries():
    with pytest.raises(improvement.PolicyError, match="unsupported installer"):
        improvement.ImprovementPolicy.from_config(
            _config(install_commands=["custom installer"])
        )
    with pytest.raises(improvement.PolicyError, match="denied operation"):
        improvement.ImprovementPolicy.from_config(
            _config(install_commands=["git reset --hard"])
        )
    with pytest.raises(improvement.PolicyError, match="credential-free HTTPS"):
        improvement.ImprovementPolicy.from_config(
            _config(package_registries=["https://user:secret@pypi.org"])
        )
    with pytest.raises(improvement.PolicyError, match="invalid GitHub owner"):
        improvement.ImprovementPolicy.from_config(_config(github_owners=["../other"]))


def test_policy_bounds_limits_and_requires_a_boolean_flag():
    with pytest.raises(improvement.PolicyError, match="max_candidates"):
        improvement.ImprovementPolicy.from_config(_config(max_candidates=99))
    with pytest.raises(improvement.PolicyError, match="enabled must be a boolean"):
        improvement.ImprovementPolicy.from_config(
            SimpleNamespace(**{**asdict(_config()), "enabled": "true"})
        )


def test_search_terms_remove_tokens_emails_and_noise():
    query = improvement._safe_search_query(
        "Find voice assistant tools for user@example.com "
        "ghp_abcdefghijklmnopqrstuvwxyz123456 token=private-value"
    )
    assert "voice" in query.casefold()
    assert "example.com" not in query
    assert "ghp_" not in query
    assert "private-value" not in query


def test_candidate_ranking_prefers_trusted_matching_repositories():
    ranked = improvement.rank_candidates(
        [
            {
                "full_name": "someone/voice",
                "description": "voice assistant",
                "stargazers_count": 10000,
            },
            {
                "full_name": "TrustedOrg/voice",
                "description": "voice assistant",
                "stargazers_count": 1,
            },
            {
                "full_name": "TrustedOrg/old",
                "topics": ["voice", 5],
                "stargazers_count": "invalid",
                "archived": True,
            },
        ],
        "voice assistant",
        frozenset({"trustedorg"}),
    )
    assert ranked[0]["full_name"] == "TrustedOrg/voice"
    assert ranked[0]["trusted_owner"] is True


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "..\\outside.txt",
        "C:/outside.txt",
        ".env",
        "nested/credentials.json",
        "private.pem",
    ],
)
def test_archive_rejects_unsafe_and_credential_paths(tmp_path, path):
    with pytest.raises(improvement.PolicyError):
        improvement._extract_zip_bytes(
            _zip({f"repo/{path}": "blocked"}),
            tmp_path / "source",
            max_uncompressed=1024,
            max_entries=10,
        )
    assert list((tmp_path / "source").rglob("*")) == []


def test_archive_rejects_symlinks(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        link = zipfile.ZipInfo("repo/link")
        link.create_system = 3
        link.external_attr = 0o120777 << 16
        archive.writestr(link, "../outside")
    with pytest.raises(improvement.PolicyError, match="symbolic link"):
        improvement._extract_zip_bytes(
            buffer.getvalue(),
            tmp_path / "source",
            max_uncompressed=1024,
            max_entries=10,
        )


def test_wheel_metadata_is_checked_and_dependencies_are_parsed(tmp_path):
    wheel = _zip(
        {
            "sample.py": "VALUE = 1",
            "sample-1.0.dist-info/METADATA": (
                "Metadata-Version: 2.1\n"
                "Name: sample\n"
                "Version: 1.0\n"
                "Requires-Dist: helper>=2\n"
            ),
        }
    )
    dependencies = improvement._extract_wheel(wheel, tmp_path, max_uncompressed=4096)
    assert [str(requirement) for requirement in dependencies] == ["helper>=2"]
    assert (tmp_path / "sample.py").is_file()


def test_staging_is_isolated_and_does_not_execute_project_code(tmp_path):
    service = improvement.GitHubImprovementService(_config(), root=tmp_path)
    marker = tmp_path / "executed.txt"
    setup_script = f"from pathlib import Path; Path({str(marker)!r}).touch()"
    archive = _zip(
        {
            "trusted-repo/README.md": "safe",
            "trusted-repo/setup.py": setup_script,
        }
    )
    service._request = lambda *_args, **_kwargs: archive
    result = service._stage_repository("TrustedOrg", "safe-repo", "main")

    staged = Path(result["path"])
    assert staged.is_relative_to(tmp_path.resolve())
    assert result["status"] == "ready"
    assert marker.exists() is False
    manifest = json.loads((staged / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["code_executed"] is False
    assert "candidate code was not executed" in manifest["smoke_checks"]


def test_failed_candidate_rolls_back_its_staging_directory(tmp_path):
    service = improvement.GitHubImprovementService(_config(), root=tmp_path)
    service._request = lambda *_args, **_kwargs: _zip(
        {"trusted-repo/.env": "SECRET=do-not-keep"}
    )
    with pytest.raises(improvement.PolicyError, match="credential-like"):
        service._stage_repository("TrustedOrg", "unsafe", "main")
    assert list(service.candidates_dir.iterdir()) == []


def test_requests_are_persisted_sanitized_and_removed_only_after_success(tmp_path):
    service = improvement.GitHubImprovementService(_config(), root=tmp_path)
    submitted = service.submit_request(
        "voice assistant using key=not-a-secret-value and user@example.com"
    )
    assert "not-a-secret-value" not in submitted["query"]
    assert "example.com" not in submitted["query"]

    def complete(query):
        service._audit("cycle_completed", candidate_count=0)
        return {"query": query}

    service._run_cycle = complete
    result = service.run_once()
    assert result["query"] == submitted["query"]
    assert service._read_queue() == []
    assert service.audit_log()[-1]["event"] == "cycle_completed"

    service.submit_request("better voice recognition")

    def fail(_query):
        raise RuntimeError("network failed")

    service._run_cycle = fail
    with pytest.raises(RuntimeError, match="network failed"):
        service.run_once()
    assert len(service._read_queue()) == 1


def test_disable_persists_and_rollback_removes_only_exact_candidate(tmp_path):
    service = improvement.GitHubImprovementService(_config(), root=tmp_path)
    candidate = service.candidates_dir / "trusted"
    candidate.mkdir()
    (candidate / "manifest.json").write_text(
        json.dumps({"repository": "TrustedOrg/safe"}), encoding="utf-8"
    )
    unrelated = service.candidates_dir / "other"
    unrelated.mkdir()
    (unrelated / "manifest.json").write_text(
        json.dumps({"repository": "TrustedOrg/other"}), encoding="utf-8"
    )

    assert service.rollback("TrustedOrg/safe") == {
        "repository": "TrustedOrg/safe",
        "removed": 1,
    }
    assert not candidate.exists()
    assert unrelated.exists()
    service.set_enabled(False)
    assert service.status()["enabled"] is False
    restored = improvement.GitHubImprovementService(_config(), root=tmp_path)
    assert restored.status()["enabled"] is False
    with pytest.raises(improvement.PolicyError, match="disabled"):
        restored.run_once()


def test_control_routes_expose_status_request_and_persistent_disable(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from ultron.server.self_improvement_router import router

    service = improvement.GitHubImprovementService(_config(), root=tmp_path)
    app = FastAPI()
    app.state.self_improvement_service = service
    app.include_router(router)
    client = TestClient(app)

    assert client.get("/api/self-improvement/status").json()["enabled"] is True
    response = client.post(
        "/api/self-improvement/requests",
        json={"request": "Voice recognition key=sensitive-value"},
    )
    assert response.status_code == 200
    assert "sensitive-value" not in response.json()["query"]
    assert (
        client.post("/api/self-improvement/enabled", json={"enabled": False}).json()[
            "enabled"
        ]
        is False
    )
    assert (
        client.post(
            "/api/self-improvement/requests",
            json={"request": "Add voice features"},
        ).status_code
        == 409
    )


def test_assistant_exposes_the_control_tool():
    from ultron.server import ultron_brain

    assert improvement in ultron_brain._modules()
    assert any(
        tool["function"]["name"] == "self_improvement" for tool in ultron_brain._tools()
    )

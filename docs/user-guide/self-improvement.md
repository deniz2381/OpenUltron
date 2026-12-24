# Guarded self-improvement discovery

Ultron can research GitHub projects for requested capabilities or reported
failures, then stage allowlisted projects and compatible pure-Python wheels in
`~/.openjarvis/self_improvement/candidates` (or the configured OpenJarvis data
directory). The feature is off by default. It never imports or executes
downloaded project code, runs shell or Git commands, changes the application
source tree, installs system-wide packages, publishes, or merges.

Opt in only after setting trusted GitHub owners and package registry hosts:

```toml
[self_development]
enabled = true
interval_hours = 24
github_owners = ["your-trusted-owner"]
package_registries = ["https://pypi.org", "https://files.pythonhosted.org"]
install_commands = ["install-pure-python-wheels"]
max_disk_mb = 512
max_network_mb = 50
max_candidates = 3
max_packages = 20
```

The installer accepts only its built-in `install-pure-python-wheels` operation.
It downloads compatible universal wheels directly from the allowlisted PyPI
hosts and unpacks them into each candidate's isolated `dependencies` directory;
it does not invoke pip, package build backends, setup scripts, or test code.
Projects requiring unavailable or incompatible wheels are rejected and removed.
Candidate paths,
credential-like files, unsafe archives, registry hosts, cycle frequency,
network bytes, disk usage, candidate count, package count, and request queue
length are bounded. Only one discovery cycle can run at a time.

Use the assistant `self_improvement` tool or authenticated API endpoints:

| Action | Endpoint |
| --- | --- |
| Queue a sanitized research request | `POST /api/self-improvement/requests` |
| Run discovery now | `POST /api/self-improvement/run` |
| Inspect status or audit history | `GET /api/self-improvement/status` or `/audit` |
| Enable/disable the configured scheduler | `POST /api/self-improvement/enabled` |
| Roll back one exact staged repository | `POST /api/self-improvement/rollback` |

The scheduler starts a cycle immediately on startup when configured and
enabled. Disabling is persisted locally and stops future cycles. A failed
candidate is removed; rollback removes only candidate directories whose
manifest exactly matches the requested `owner/repository`. Audit entries
record requests, candidate outcomes, and control changes, but not credentials.
Requests should describe capabilities or failures only; sensitive values and
email addresses are removed from GitHub search terms.

`ready` means the non-executing smoke checks passed: source exists, credential
paths were rejected, dependency files remain isolated, wheel metadata matches
the install manifest, and candidate code was not executed. It does **not**
activate the project or make its code available to the running assistant. An
operator must review candidate artifacts before any separate integration
decision.

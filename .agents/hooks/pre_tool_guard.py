#!/usr/bin/env python3
"""Antigravity PreToolUse & Stop safety guard for ASSET Simulator.

Implements the official Antigravity hooks.json contract:
- PreToolUse: reads camelCase JSON from stdin (`toolCall.args.CommandLine`) and
  prints `{"decision": "allow"|"deny", "reason": "..."}` to stdout (exit 0 ALWAYS).
- Stop (`--stop` or `hookEventName == "Stop"`): verifies no forbidden secrets
  or databases are staged in git before allowing normal termination.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path("/home/ubuntu/Asset")

PROTECTED_SERVICES = (
    "second-brain",
    "energy-agent",
    "pv-developer",
    "personal-assistant",
    "budget",
    "ceo",
    "system1-",
    "qdrant",
    "memgraph",
    "redis",
    "ece-audit",
    "caddy",
)

DANGEROUS_SYSTEMCTL_VERBS = ("stop", "restart", "kill", "disable", "mask")

FORBIDDEN_GIT_ADD_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        ".env (usare solo .env.example)",
        re.compile(
            r"(?:^|[\s'\"/=])\.env(?:\.(?!example\b)[A-Za-z0-9._-]+)?(?=$|[\s'\"])",
            re.IGNORECASE,
        ),
    ),
    (
        "configurazione Supabase (supabase_config.json / supabase_config.js)",
        re.compile(
            r"(?:^|[\s'\"/=])supabase_config\.(?:json|js)(?=$|[\s'\"])",
            re.IGNORECASE,
        ),
    ),
    (
        "database (*.db* / *.sqlite*)",
        re.compile(
            r"(?:^|[\s'\"/=])[^\s'\"]*\.(?:db|sqlite)(?:[^\s'\"]*)?(?=$|[\s'\"])",
            re.IGNORECASE,
        ),
    ),
    (
        "directory backups/",
        re.compile(
            r"(?:^|[\s'\"/=])backups(?:/[^\s'\"]*)?(?=$|[\s'\"])",
            re.IGNORECASE,
        ),
    ),
    (
        "token o credenziali (oauth_tokens* / client_secret*.json / service_account*.json / .sbp_token)",
        re.compile(
            r"(?:^|[\s'\"/=])(?:[^\s'\"]*oauth_tokens[^\s'\"]*|[^\s'\"]*client_secret[^\s'\"]*\.json|[^\s'\"]*service_account[^\s'\"]*\.json|[^\s'\"]*\.sbp_token)(?=$|[\s'\"])",
            re.IGNORECASE,
        ),
    ),
)

STAGED_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:^|/)\.env(?:\.(?!example$)[^/]+)?$", re.IGNORECASE),
    re.compile(r"(?:^|/)supabase_config\.(?:json|js)$", re.IGNORECASE),
    re.compile(r"\.(?:db|sqlite)(?:-[^/]+)?$", re.IGNORECASE),
    re.compile(r"(?:^|/)backups/", re.IGNORECASE),
    re.compile(r"(?:^|/)oauth_tokens", re.IGNORECASE),
    re.compile(r"(?:^|/)client_secret[^/]*\.json$", re.IGNORECASE),
    re.compile(r"(?:^|/)service_account[^/]*\.json$", re.IGNORECASE),
    re.compile(r"(?:^|/)\.sbp_token$", re.IGNORECASE),
)


def emit(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def read_stdin_json() -> dict[str, Any]:
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def check_protected_services(cmd: str) -> tuple[bool, str]:
    """Protect all sibling systemd services, enforce caddy validate gate, and restrict PM2 stop/delete/kill."""
    if re.search(r"\bcaddy\s+stop\b", cmd):
        return False, "BLOCCATO: vietato eseguire `caddy stop` (servizio infrastrutturale protetto)."

    if re.search(r"\bcaddy\s+reload\b", cmd) and not re.search(r"\bcaddy\s+validate\b", cmd):
        return (
            False,
            "BLOCCATO: `caddy reload` consentito solo dopo `caddy validate --config /etc/caddy/Caddyfile` nello stesso flusso.",
        )

    # Check PM2 commands: allow stop/delete only on `asset-app`; block `pm2 kill` and any other target
    for match in re.finditer(r"\bpm2\s+([^\n;&|]+)", cmd, flags=re.IGNORECASE):
        segment = match.group(1).strip()
        tokens = re.findall(r"[^\s'\"]+", segment)
        positional = [t for t in tokens if not t.startswith("-")]
        if not positional:
            continue
        verb = positional[0].lower()
        targets = [t for t in positional[1:]]

        if verb == "kill":
            return False, "BLOCCATO: vietato eseguire `pm2 kill` (terminerebbe il demone PM2 globale)."

        if verb in ("stop", "delete", "restart", "reload"):
            if not targets or any(t.lower() != "asset-app" for t in targets):
                return (
                    False,
                    f"BLOCCATO: `pm2 {verb}` consentito esclusivamente su `asset-app` (target rilevati: {', '.join(targets) or 'nessuno'}).",
                )

    # Check systemctl commands
    for match in re.finditer(r"\bsystemctl\s+([^\n;&|]+)", cmd, flags=re.IGNORECASE):
        segment = match.group(1).strip()
        tokens = re.findall(r"[^\s'\"]+", segment)
        if not tokens:
            continue
        positional = [t for t in tokens if not t.startswith("-")]
        if len(positional) < 2:
            continue

        verb = positional[0].lower()
        targets = [t.lower() for t in positional[1:]]

        if verb == "reload" and any("caddy" in t for t in targets):
            if not re.search(r"\bcaddy\s+validate\b", cmd):
                return (
                    False,
                    "BLOCCATO: `systemctl reload caddy` consentito solo dopo `caddy validate --config /etc/caddy/Caddyfile`.",
                )
            continue

        if verb in DANGEROUS_SYSTEMCTL_VERBS:
            for target in targets:
                for protected in PROTECTED_SERVICES:
                    if protected in target:
                        return (
                            False,
                            f"BLOCCATO: vietato eseguire `systemctl {verb}` sul servizio protetto `{target}`.",
                        )

    return True, ""


def check_git_add_secrets(cmd: str) -> tuple[bool, str]:
    """Block explicit `git add` of secrets, Supabase configs, DB files, or backups/."""
    for match in re.finditer(r"\bgit\b[^;\n|&]*\badd\b([^;\n|&]*)", cmd):
        args_part = match.group(1)
        for label, pattern in FORBIDDEN_GIT_ADD_PATTERNS:
            if pattern.search(args_part):
                return (
                    False,
                    f"BLOCCATO: vietato aggiungere file sensibile/protetto con `git add` ({label}). Verifica `.gitignore` e `AGENTS.md`.",
                )
    return True, ""


def check_git_push_harness_reminder(cmd: str, workspace: Path) -> str | None:
    """Warn (non-blocking) on `git push` if outgoing code diff omits CAO memory."""
    if not re.search(r"\bgit\s+push\b", cmd) or "--dry-run" in cmd:
        return None
    if not (workspace / ".git").exists():
        return None

    changed_paths: list[str] = []
    for rev_range in ("@{u}..HEAD", "HEAD~1..HEAD"):
        try:
            proc = subprocess.run(
                ["git", "diff", "--name-only", rev_range],
                cwd=str(workspace),
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                changed_paths = [p.strip() for p in proc.stdout.splitlines() if p.strip()]
                break
        except (OSError, subprocess.TimeoutExpired):
            continue

    if not changed_paths:
        return None

    touches_code = any(
        p == "index.html" or p == "sw.js" or p.startswith(("src/", "tools/"))
        for p in changed_paths
    )
    touches_harness = any(
        p in (
            "docs_agent_memory/LESSONS.md",
            "docs_agent_memory/ERROR_MEMORY.md",
            ".agents/memory/learned_rules.md",
        )
        for p in changed_paths
    )
    if touches_code and not touches_harness:
        return (
            "PROMEMORIA HARNESS PRE-PUSH: i commit in uscita modificano `index.html`, `src/`, `sw.js` o `tools/` "
            "senza aver aggiornato `docs_agent_memory/LESSONS.md`, `ERROR_MEMORY.md` o `.agents/memory/learned_rules.md`. "
            "Se stai chiudendo un bugfix non banale o una nuova feature, aggiorna la memoria CAO ed esegui `npm run sb:sync -- --apply`."
        )
    return None


def handle_pre_tool_use(payload: dict[str, Any]) -> dict[str, Any]:
    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    cmd = (
        args.get("CommandLine")
        or args.get("commandLine")
        or args.get("command")
        or ""
    )
    if not isinstance(cmd, str) or not cmd.strip():
        return {"decision": "allow"}

    cwd_str = payload.get("cwd")
    workspace = WORKSPACE_ROOT if WORKSPACE_ROOT.exists() else Path(cwd_str or ".")

    ok, reason = check_protected_services(cmd)
    if not ok:
        return {"decision": "deny", "reason": reason}

    ok, reason = check_git_add_secrets(cmd)
    if not ok:
        return {"decision": "deny", "reason": reason}

    push_warning = check_git_push_harness_reminder(cmd, workspace)
    if push_warning:
        return {"decision": "allow", "reason": push_warning}

    return {"decision": "allow"}


def handle_stop(payload: dict[str, Any]) -> dict[str, Any]:
    """Ensure no forbidden secrets/DB/backups are left staged in git before stopping."""
    if payload.get("continuationActive"):
        return {"decision": "allow"}

    termination_reason = payload.get("terminationReason", "NO_TOOL_CALL")
    if termination_reason not in ("", "NO_TOOL_CALL"):
        return {"decision": "allow"}

    workspace = WORKSPACE_ROOT if WORKSPACE_ROOT.exists() else Path(payload.get("cwd") or ".")
    if not (workspace / ".git").exists():
        return {"decision": "allow"}

    try:
        res = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode == 0:
            flagged = [
                line.strip()
                for line in res.stdout.splitlines()
                if line.strip() and any(p.search(line.strip()) for p in STAGED_SECRET_PATTERNS)
            ]
            if flagged:
                return {
                    "decision": "continue",
                    "reason": (
                        "ATTENZIONE SICUREZZA (Stop Hook): risultano file sensibili nello staging git: "
                        + ", ".join(flagged[:5])
                        + ". Esegui `git reset HEAD <file>` prima di terminare o committare."
                    ),
                }
    except Exception:
        return {"decision": "allow"}

    return {"decision": "allow"}


def main() -> int:
    payload = read_stdin_json()
    is_stop = "--stop" in sys.argv or payload.get("hookEventName") == "Stop"
    result = handle_stop(payload) if is_stop else handle_pre_tool_use(payload)
    emit(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

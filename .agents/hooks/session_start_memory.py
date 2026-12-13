#!/usr/bin/env python3
"""Antigravity SessionStart hook for ASSET Simulator.

Reads camelCase JSON from stdin and returns an official `injectSteps` payload
loading counts + last 3 lessons from `docs_agent_memory/LESSONS.md`,
`ERROR_MEMORY.md`, and `.agents/memory/learned_rules.md`, alongside Asset
operational invariants. Always exits 0.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

WORKSPACE_ROOT = Path("/home/ubuntu/Asset")


def parse_table_rows(path: Path) -> list[list[str]]:
    if not path.exists():
        return []
    rows: list[list[str]] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        if re.match(r"^\|\s*:?-{2,}", stripped):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        rows.append(cells)
    # Exclude header row
    return rows[1:] if len(rows) > 1 else []


def count_learned_rules(path: Path) -> int:
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8", errors="ignore")
    return len(re.findall(r"^###\s+RULE-", text, flags=re.MULTILINE))


def main() -> int:
    raw = sys.stdin.read().strip()
    payload = {}
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = {}

    cwd_str = payload.get("cwd")
    workspace = WORKSPACE_ROOT if WORKSPACE_ROOT.exists() else Path(cwd_str or ".")

    lessons_path = workspace / "docs_agent_memory" / "LESSONS.md"
    errors_path = workspace / "docs_agent_memory" / "ERROR_MEMORY.md"
    learned_rules_path = workspace / ".agents" / "memory" / "learned_rules.md"

    lesson_rows = parse_table_rows(lessons_path)
    error_rows = parse_table_rows(errors_path)
    learned_rules_count = count_learned_rules(learned_rules_path)

    last_three = lesson_rows[-3:] if lesson_rows else []
    lessons_preview_lines = []
    for row in last_three:
        lesson_id = row[0] if len(row) > 0 else "?"
        cond = row[2] if len(row) > 2 else ""
        action = row[3] if len(row) > 3 else ""
        outcome = row[4] if len(row) > 4 else ""
        lessons_preview_lines.append(
            f"  * {lesson_id}: {cond} -> {action} ({outcome})"
        )
    lessons_block = "\n".join(lessons_preview_lines) if lessons_preview_lines else "  * (nessuna lezione registrata)"

    message = (
        "[ASSET SIMULATOR — MEMORIA PROCEDURALE OBBLIGATORIA]\n"
        f"Prima di modificare codice o eseguire operazioni, consulta `AGENTS.md`, "
        f"`docs_agent_memory/LESSONS.md` ({len(lesson_rows)} lezioni CAO), "
        f"`docs_agent_memory/ERROR_MEMORY.md` ({len(error_rows)} regressioni) e "
        f"`.agents/memory/learned_rules.md` ({learned_rules_count} regole procedurali).\n"
        "Ultime 3 lezioni CAO:\n"
        f"{lessons_block}\n"
        "Invarianti vincolanti:\n"
        "- URL & Runtime: `https://www.atlascapital.it/business` (`basic_auth` solo `fabio`), `:3000` PM2 `asset-app`. MAI fermare/riavviare servizi systemd o altri processi PM2.\n"
        "- PWA Relative Paths & Cache-Bust: usare esclusivamente path `./` in `index.html`, `manifest.json`, `sw.js`; su modifiche app-shell bumpare `main.js?v=N` e `CACHE_NAME` in `sw.js` nello stesso commit.\n"
        "- Worker & Modello: `node -c src/worker/simulation.worker.js` obbligatorio prima dei test; 100% parametri in Supabase (`domMap` + `setupEventListeners()`); conservazione IVA (`pendingRefund`) e formule ExcelJS acicliche (`{ formula, result }`).\n"
        "- Verification & Sync: eseguire `npm test` dopo le modifiche; `npm run sb:sync` (`--apply` per scrivere su Second Brain `:5001`); per note `[ECOSYSTEM]` usare `/home/ubuntu/.gemini/config/plugins/atlas-ecosystem-core/scripts/ecosystem_memory_sync.py`.\n"
        "- Sicurezza Segreti: MAI committare `supabase_config.json`, `supabase_config.js`, `.env*` (eccetto `.env.example`), `*.db*`, `*.sqlite*`, `backups/`."
    )

    output = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": message,
                }
            }
        ]
    }
    sys.stdout.write(json.dumps(output, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

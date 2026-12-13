# ASSET Simulator — `.agents` Pointer

> **Single Source of Truth:** leggere [`../AGENTS.md`](../AGENTS.md) nella root del workspace (`/home/ubuntu/Asset/AGENTS.md`).

Questo file sostituisce la configurazione monolitica precedente per rispettare il limite di 24 KB per file di regole in Antigravity senza duplicazioni.

## Dove trovare regole, memoria e subagenti

- **Manuale operativo principale:** [`AGENTS.md`](../AGENTS.md) (`https://www.atlascapital.it/business`, `:3000` PM2 `asset-app`, percorsi PWA `./`, invarianti worker/IVA/ExcelJS/Supabase, `npm test`, `npm run sb:sync`)
- **Regole always-on:** [`.agents/rules/conflict_resolution.md`](rules/conflict_resolution.md) e [`.agents/rules/online_grounding.md`](rules/online_grounding.md)
- **Memoria CAO & Errori:** [`docs_agent_memory/LESSONS.md`](../docs_agent_memory/LESSONS.md), [`docs_agent_memory/ERROR_MEMORY.md`](../docs_agent_memory/ERROR_MEMORY.md), [`docs_agent_memory/SPEC_DECISIONI_UTENTE.md`](../docs_agent_memory/SPEC_DECISIONI_UTENTE.md)
- **Memoria di dominio:** [`.agents/memory/`](memory/) (`learned_rules.md`, `episodic_case_history.json`, `lender_benchmarks.json`, `semantic_grounding.md`)
- **Subagenti, Schemi & Hook:** [`.agents/agents/`](agents/), [`.agents/schemas/`](schemas/), [`.agents/hooks.json`](hooks.json)

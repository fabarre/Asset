# ASSET Simulator — Agent Operating Manual (`AGENTS.md`)

> **Workspace:** `/home/ubuntu/Asset` (Solar & BESS M&A Deal Simulator — Vanilla JS SPA + Web Worker + ExcelJS + Supabase)
> **Public URL:** `https://www.atlascapital.it/business` (`basic_auth` solo `fabio`)
> **Local Runtime:** `http://127.0.0.1:3000` — PM2 process `asset-app`
> **PWA Paths:** Tutte le risorse dell'app shell (`index.html`, `manifest.json`, `sw.js`, script/icon) DEVONO usare **percorsi relativi `./`** (es. `./src/main.js`, `./icon.svg`) per compatibilità sotto `/business`.

---

## 1. Mappa dell'Harness & Memoria

- **Regole Always-On (`.agents/rules/`):**
  - [`conflict_resolution.md`](.agents/rules/conflict_resolution.md) — priorità degrado termico BESS (`SoH > 3.5%/anno` o `T_cell > 35°C`) su arbitraggio; integrità 8.760 ore su anno 2025.
  - [`online_grounding.md`](.agents/rules/online_grounding.md) — web search grounding (EURIBOR, GSE RID, GME Centro Nord, parametri NMC/LFP) con Verification Gate obbligatorio (`Agent_Financial_Modeler` / `Agent_Energy_Developer`) e citazione URL sorgente.
- **Memoria Operativa (`docs_agent_memory/`):**
  - [`LESSONS.md`](docs_agent_memory/LESSONS.md) — registro CAO (Condition-Action-Outcome) delle lezioni apprese.
  - [`ERROR_MEMORY.md`](docs_agent_memory/ERROR_MEMORY.md) — storico regressioni, root cause e verifiche bloccanti.
  - [`SPEC_DECISIONI_UTENTE.md`](docs_agent_memory/SPEC_DECISIONI_UTENTE.md) — decisioni architetturali e di dominio confermate dall'utente.
- **Memoria Dominio (`.agents/memory/`):**
  - [`semantic_grounding.md`](.agents/memory/semantic_grounding.md) — Ground Truth fiscale/IVA/TUIR, Project Finance Act/360, DSCR/LLCR, fisica PV/BESS.
  - [`learned_rules.md`](.agents/memory/learned_rules.md) — regole procedurali `RULE-PROC-01..08`.
  - [`episodic_case_history.json`](.agents/memory/episodic_case_history.json) — casi storici reali con test di riferimento.
  - [`lender_benchmarks.json`](.agents/memory/lender_benchmarks.json) — pool bancari italiani (IMI CIB, UniCredit, CDP/BEI, BPER/CA).
- **Subagenti Specializzati (`.agents/agents/`):**
  - `adversarial_auditor/agent.md` — Devil's Advocate (identità contabili, Excel DAG, conservazione IVA, E2E).
  - `code_engineer/agent.md` — Worker ES6+, UI `domMap`, ExcelJS, PWA cache-bust.
  - `energy_expert/agent.md` — PVGIS 5.3/5.4, 3D-MILP BESS, SoH Arrhenius, TIDE 15-min & perdite MT/BT.
  - `finance_modeler/agent.md` — Cashflow mensile/annuale, Act/360, preammortamento, DSCR/LLCR, IRR, cash sweep.
  - `fiscal_expert/agent.md` — IVA pass-through CF11, Modello TR, F24, OIC 16, Art. 84/96/102/110 TUIR.
- **Schemas, Skills & Workflows:** `.agents/schemas/` (`audit_report`, `energy_payload`, `financial_payload`, `fiscal_payload`), `.agents/skills/` (11 skill tra cui `cer-regulatory-framework`, `energy-bess-physics`, `excel-native-audit`, `financial-modeling-engine`, `tax-corporate-accounting`, `frontend-architecture-perf`, `asset-browser`, `supabase*`), `.agents/workflows/` (`multiagent_harness_workflow.md`, `sbtd_verification_cycle.md`), `.agents/scripts/` (`auto_reflexion.mjs`, `memory_router.mjs`, `validate_schemas.mjs`, `run_verified_pipeline.mjs`).

---

## 2. Orchestratore & Roster Logico (Comitato di Controllo)

- **Comitato_Orchestrator** (`SBTD_Verification_Cycle` / `Multiagent_Harness_Workflow` a 5 fasi):
  1. **`Agent_MA_Expert`** — Due diligence bancaria (LTV, DSCR >= 1.15-1.25x, LLCR), PPA On-Site, Replacement Reserve BESS da SoH, Unlevered/Levered IRR, vincoli CER/PNRR 2026, Cash Sweep & Dividend Lock.
  2. **`Agent_Financial_Modeler`** — Flussi orari/annuali, NPV/PI/LCOE/LCOS, sbilanciamento GME, PUN Centro Nord, incentivi CER/TIAD (`CACV_t = TRAS + cPR * P_{z,t}`), DDL Supabase (`NUMERIC`/`DECIMAL(12,4)`), separazione SPV vs Holding/Sponsor, IVA di cassa CF11 per categoria e per riga (`plant_custom_costs.vat_rate`, NULL = 22%).
  3. **`Agent_Energy_Developer`** — PVGIS 5.3/5.4 (mappatura 2025, W -> kW), curve carico industriali, modello elettro-termico BESS (Grimaldi/Polito, Kumtepeli/TUM), calendar/cycle aging NMC/LFP, dual-resolution oraria & quart'oraria (TIDE 2026: 96 ISP/giorno, perdite +2.3% MT / +5.2% BT), ottimizzazione MILP/MINLP (< 100ms in JS ES6+).
  4. **`Agent_Frontend_Engineer`** — SPA frameless HTML5 + Tailwind + Vanilla JS ES6+ (zero React/Vue/Angular), batch upload Supabase 8.760 ore (chunk <= 1000 con retry/backoff), persistenza 1-to-1 UI/DB, Chart.js 60 FPS con decimation, niente meta tag CSP rigidi che bloccano script inline.
  5. **`Module_CER_Specialist`** — TIDE (Del. 268/2025, 270/25), TIAD (Del. 727/2022), CACER MASE, PNRR 2026 (cumulabilità <= 40%, comuni < 50k abitanti, scadenze 30/06/2026 e 31/12/2027), net separation RID (SPV) vs condivisa (CER).

---

## 3. Invarianti Tecniche & Contabili Obbligatorie

1. **Worker Syntax Validation (`worker_syntax_validation_rule`):** prima di qualsiasi test o consegna dopo modifiche a `src/worker/simulation.worker.js`, eseguire OBBLIGATORIAMENTE `node -c src/worker/simulation.worker.js`. Un errore di sintassi blocca il Web Worker silenziosamente con tutti i KPI a `0`.
2. **Data Persistence 1-to-1 (`database_persistence_rule`):** tutti i parametri variabili (Impianti, Finanza, CER/RID) devono risiedere in Supabase (`plants`, `simulation_config`, ecc.) senza fallback su `localStorage` o default statici nel DOM. Ogni nuovo input richiede aggiornamento di `domMap` e inclusione in `setupEventListeners()` in `src/main.js`.
3. **Divieto di Hardcoding Finanziario (`parametric_financial_model_rule`):** mai fissare come costanti statiche variabili di Debito, Preammortamento, IDC, CAPEX o aliquote IVA. Ogni parametro deve avere controllo UI, mapping in `domMap`, estrazione in `collectInputs()` e calcolo parametrico nel worker.
4. **Conservazione Credito IVA & Ordine Post-Compensazione (`vat_credit_conservation_rule`, `post_compensation_assignment_rule`):**
   - L'IVA è pass-through sul solo cash flow mensile (non tocca P&L né IRR).
   - `vatCredit` NON si azzera alla presentazione del Modello TR se `lag > 0`: entra in `pendingRefund` e si riduce SOLO all'accredito monetario (`refundRec > 0`) o in compensazione F24 (`comp > 0`).
   - Qualsiasi variabile di flusso (`taxes`, `debtSvc`, `vatRemit`) soggetta a compensazione va letta **strettamente DOPO** il blocco algebrico di riduzione (`taxesOut[i] -= comp`).
5. **Integrità Formule ExcelJS (`excel_formula_acyclicity_rule`, `excel_native_formula_precomputed_rule`):** nessuna dipendenza circolare in `src/excelExport.js` (interessi su Beginning Balance / saldo precedente; subtotali esclusi da range figli); ogni cella calcolata usa `{ formula: '...', result: valore }`.
6. **Layout Simmetrico Dashboard (`dashboard_ui_layout_rule`):** mantenere righe KPI simmetriche (`lg:grid-cols-5`) ed evitare `lg:grid-cols-9/10`; gerarchia da EV -> Debito -> IRR.
7. **Cache-Bust Sincronizzato PWA (`shell_cache_bump_rule`):** ad ogni modifica di `index.html`, `src/main.js` o `sw.js`, incrementare `main.js?v=N` in `index.html` e bumpare `CACHE_NAME = 'asset-shell-vM'` in `sw.js` nello stesso commit, mantenendo tutti i percorsi relativi (`./`).
8. **Salvataggio Real-Time Righe di Dettaglio (`budget_row_realtime_save_rule`):** esborsi CAPEX datati, eventi OPEX ricorrenti e `plant_custom_costs` persistono subito su DB alla conferma riga (rispettando `canWrite()` per il ruolo viewer); contatori budget sempre netti con IVA/lordo derivati automaticamente.
9. **Migrazioni Supabase Backup-First (`prod_migration_backup_rule`):** l'ambiente attivo è **`prod` (`bfszzyeysqijxrqxsofk` — `Business_Plan_OVH`)** (`dev` è dismesso). Prima di qualsiasi DDL/DML su `prod`:
   - eseguire `node tools/backup.mjs run prod` e annotare il dump;
   - scrivere file versionato `migration_*.sql` con `BEGIN/COMMIT`, clausole idempotenti (`ADD COLUMN IF NOT EXISTS`) e `ROLLBACK` commentato;
   - verificare schema/RLS via `node tools/sb.mjs <tables|counts|rls|query|advisors> prod`.
   - Per cloning Master -> Target: `npx supabase db dump --db-url "postgresql://postgres.[ID]:[PWD_URL_ENCODED]@[POOLER_HOST]:6543/postgres" > master_init_schema.sql` (usare Connection Pooler `:6543` ed escape `@ -> %40`) seguito da `node clone_supabase.js`.

---

## 4. PEV, Test Suite, Second Brain Sync & Sicurezza Ecosistema

- **Gate PEV Locale:**
  - `node -c src/worker/simulation.worker.js`
  - `npm test` (`test_worker.mjs`, `test_excel_export.mjs`, `test_pdf_export.mjs`, `test_excel_formulas_reactivity.mjs`)
  - Suite avanzate su modifiche critiche: `node tests/financial_invariants_suite.mjs`, `npm run test:e2e`, `npm run test:xss`
- **CAO Auto-Learning & Second Brain Sync (`:5001`):**
  - Dopo bugfix non banali, correzioni utente o nuove decisioni architetturali, aggiornare `docs_agent_memory/{LESSONS,ERROR_MEMORY,SPEC_DECISIONI_UTENTE}.md` (e `.agents/memory/learned_rules.md` se regola procedurale).
  - Esportare benchmark e regole al vault Second Brain (`http://127.0.0.1:5001/api/v1/vault/synthesis`):
    - Anteprima sicura: `npm run sb:sync` (default `--dry-run`)
    - Scrittura effettiva: `npm run sb:sync -- --apply`
  - Per note `[ECOSYSTEM]` trasversali usare `/home/ubuntu/.gemini/config/plugins/atlas-ecosystem-core/scripts/ecosystem_memory_sync.py`.
- **Isolamento Servizi & Segreti:**
  - **MAI** modificare altri workspace (`/home/ubuntu/{budget,second-brain,energy-agent,developer,personal,CEO}`) né fermare/riavviare servizi systemd (`second-brain*`, `energy-agent*`, `pv-developer*`, `personal-assistant*`, `budget*`, `ceo`, `system1-*`, `qdrant`, `memgraph`, `redis`, `ece-audit`, `caddy`) o processi PM2 diversi da `asset-app`. `caddy reload` è consentito solo dopo `caddy validate`.
  - **MAI** committare o eseguire `git add` su `supabase_config.json`, `supabase_config.js`, `.env*` (eccetto `.env.example`), `*.db*`, `*.sqlite*`, `backups/`, `scratch/.sbp_token`, `client_secret*.json`.
- **Autonomous Git Sync (`autonomous_git_sync_rule`):** solo dopo PEV verde e verifica assenza segreti (`git status`), eseguire `git add` mirato, commit semantico (`feat:`, `fix:`, `docs:`, `test:`) e `git push origin main`.

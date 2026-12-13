# ASSET Simulator — Decisioni Architetturali e di Dominio (`SPEC_DECISIONI_UTENTE.md`)

> Raccoglie le scelte confermate dall'utente che vincolano architettura, deployment, database e modellazione.

## 1. Deployment, URL & Rete

- **URL Pubblica di Produzione:** `https://www.atlascapital.it/business` dietro Caddy reverse proxy con `basic_auth` riservata al solo utente `fabio`.
- **Servizio Locale:** porta `:3000`, gestito da PM2 con nome processo **`asset-app`**.
- **Regola Path Relativi PWA:** `index.html`, `manifest.json` e `sw.js` usano esclusivamente percorsi relativi `./` (`./index.html`, `./icon.svg`, `./src/main.js`, `./vendor/...`) affinché l'app funzioni correttamente sotto il prefisso `/business`.

## 2. Database & Ambienti Supabase

- **Ambiente Unico Attivo:** `prod` (`bfszzyeysqijxrqxsofk` — `Business_Plan_OVH`). L'ambiente `dev` (`Business_Plan`) è stato ufficialmente dismesso (`tools/sb.mjs` blocca comandi su `dev`).
- **Backup-First Obbligatorio:** nessuna migrazione DDL/DML su `prod` senza preventivo `node tools/backup.mjs run prod` e script SQL idempotente versionato (`BEGIN/COMMIT` + `ROLLBACK` commentato).
- **Sicurezza Credenziali:** `supabase_config.json`, `supabase_config.js` e `scratch/.sbp_token` restano strettamente esclusi da Git (solo `.example.*` tracciati).
- **Persistenza 1-to-1:** tutti i parametri utente devono persistere su Supabase (`domMap` + `setupEventListeners()`), vietato il fallback su `localStorage` o default HTML statici; le righe dettaglio CAPEX/OPEX salvano immediatamente con gate ruolo `canWrite()`.

## 3. Modellazione Finanziaria, Fiscale & Energetica

- **Parametricità Totale:** vietato hardcodare variabili di debito, grazia/preammortamento, IDC, CAPEX o aliquote IVA; ogni leva deve avere slider UI e propagarsi nel worker.
- **IVA Pass-Through (CF11):** l'IVA opera esclusivamente sul cash flow mensile (non altera P&L né IRR), con aliquote per categoria e per riga (`plant_custom_costs.vat_rate`, NULL = 22%) e conservazione patrimoniale `vatCredit` / `pendingRefund` per il Modello TR.
- **Formule ExcelJS Native:** ogni cella calcolata in `src/excelExport.js` deve usare `{ formula, result }` su grafo strettamente aciclico (DAG).
- **Vincoli BESS & Rete:** priorità al limite di sicurezza termica/degrado (`SoH <= 3.5%/anno`, `T_cell <= 35°C`) sull'arbitraggio; perdite convenzionali `+2.3%` MT e `+5.2%` BT; supporto TIDE 2026 (15-min) ed estrazione PVGIS 5.3/5.4 mappata su anno 2025.

## 4. Ecosistema & Second Brain

- **Integrazione Second Brain (`:5001`):** `npm run sb:sync` (`tools/second_brain_sync.mjs`, default `--dry-run`, `--apply` per POST `/api/v1/vault/synthesis`) pubblica benchmark bancari (`lender_benchmarks.json`), regole procedurali (`learned_rules.md`) e lezioni CAO (`LESSONS.md`) con `note_id: "asset-simulator-benchmarks-and-lessons"`.
- **Isolamento Inter-Workspace:** operazioni su `/home/ubuntu/Asset` non devono mai toccare codice o servizi systemd/PM2 degli altri 6 progetti Atlas (`budget`, `second-brain`, `energy-agent`, `developer`, `personal`, `CEO`).

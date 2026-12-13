#!/usr/bin/env node
/**
 * second_brain_sync.mjs — Zero-dependency Node ESM bridge to Second Brain (:5001).
 *
 * Compiles lender benchmarks (.agents/memory/lender_benchmarks.json),
 * procedural rules (.agents/memory/learned_rules.md), and CAO lessons
 * (docs_agent_memory/LESSONS.md) into a structured synthesis note.
 *
 * Usage:
 *   node tools/second_brain_sync.mjs            # default: --dry-run
 *   node tools/second_brain_sync.mjs --dry-run  # prints payload summary without writing
 *   node tools/second_brain_sync.mjs --apply    # POSTs synthesis to Second Brain :5001
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const TARGET_URL = process.env.SECOND_BRAIN_SYNTHESIS_URL || 'http://127.0.0.1:5001/api/v1/vault/synthesis';

function readTextSafe(relPath) {
    const absPath = path.join(ROOT, relPath);
    if (!fs.existsSync(absPath)) {
        throw new Error(`File sorgente mancante: ${absPath}`);
    }
    return fs.readFileSync(absPath, 'utf8');
}

function formatBenchmarksSection(rawJson) {
    const data = JSON.parse(rawJson);
    const macro = data.macro_indicators || {};
    const pools = Array.isArray(data.lending_pools) ? data.lending_pools : [];

    const lines = [
        `## 1. Benchmark Bancari & Macro (Market Date: ${data.market_date || 'N/A'})`,
        '',
        `- **EURIBOR 6M:** ${macro.euribor_6m ?? 'N/A'}% | **IRS 10Y:** ${macro.irs_10y ?? 'N/A'}% | **ECB Inflation Target:** ${macro.inflation_target_ecb ?? 'N/A'}% | **BTP 10Y Spread:** ${macro.italy_btp_10y_spread ?? 'N/A'} bps`,
        '',
        '| Banca / Pool | Asset Target | Max LTV | Margin (bps) | Min DSCR | Min LLCR | Grazia (m) | Upfront Fee | DSRA (m) | Cash Sweep |',
        '| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ];

    for (const p of pools) {
        const targets = Array.isArray(p.target_assets) ? p.target_assets.join(', ') : '';
        lines.push(
            `| ${p.bank_name} | ${targets} | ${p.max_ltv_pct}% | +${p.margin_bps_over_euribor} | ${p.min_dscr_target}x | ${p.min_llcr_target}x | ${p.preamortization_months_standard} | ${p.upfront_fee_pct}% | ${p.dsra_months} | ${p.cash_sweep_pct}% |`
        );
    }
    return lines.join('\n');
}

function buildPayload() {
    const benchmarksRaw = readTextSafe('.agents/memory/lender_benchmarks.json');
    const learnedRulesRaw = readTextSafe('.agents/memory/learned_rules.md').trim();
    const lessonsRaw = readTextSafe('docs_agent_memory/LESSONS.md').trim();

    const contentMarkdown = [
        '# Asset Simulator — Lender Benchmarks & Learned Rules',
        '',
        '> Sincronizzato da `/home/ubuntu/Asset` (`https://www.atlascapital.it/business`, `:3000` PM2 `asset-app`).',
        '',
        formatBenchmarksSection(benchmarksRaw),
        '',
        '---',
        '',
        '## 2. Regole Procedurali (`.agents/memory/learned_rules.md`)',
        '',
        learnedRulesRaw,
        '',
        '---',
        '',
        '## 3. Registro Lezioni CAO (`docs_agent_memory/LESSONS.md`)',
        '',
        lessonsRaw,
    ].join('\n');

    return {
        title: 'Asset Simulator — Lender Benchmarks & Learned Rules',
        content_markdown: contentMarkdown,
        category: '03_Areas',
        tags: ['asset-simulator', 'ecosystem-harness', 'benchmarks', 'cao-lessons'],
        wiki_links: ['[[Asset]]', '[[lender_benchmarks]]'],
        note_id: 'asset-simulator-benchmarks-and-lessons',
    };
}

async function main() {
    const args = process.argv.slice(2);
    if (args.includes('--help') || args.includes('-h')) {
        console.log('Uso: node tools/second_brain_sync.mjs [--dry-run | --apply]');
        process.exit(0);
    }

    const applyMode = args.includes('--apply');
    const payload = buildPayload();

    if (!applyMode) {
        console.log('[DRY-RUN] Nessuna scrittura eseguita su Second Brain.');
        console.log(`Target URL : ${TARGET_URL}`);
        console.log(`Note ID    : ${payload.note_id}`);
        console.log(`Title      : ${payload.title}`);
        console.log(`Category   : ${payload.category}`);
        console.log(`Tags       : ${JSON.stringify(payload.tags)}`);
        console.log(`Wiki Links : ${JSON.stringify(payload.wiki_links)}`);
        console.log(`Markdown   : ${Buffer.byteLength(payload.content_markdown, 'utf8')} bytes (${payload.content_markdown.split('\n').length} lines)`);
        console.log('Passa `--apply` per inviare effettivamente la sintesi a Second Brain (:5001).');
        return;
    }

    let resp;
    try {
        resp = await fetch(TARGET_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
            signal: AbortSignal.timeout(10000),
        });
    } catch (err) {
        console.error(`ERRORE connessione Second Brain (${TARGET_URL}): ${err?.message || err}`);
        process.exit(1);
    }

    const bodyText = await resp.text();
    if (!resp.ok) {
        console.error(`ERRORE HTTP ${resp.status} da ${TARGET_URL}: ${bodyText.slice(0, 500)}`);
        process.exit(1);
    }

    console.log(`OK (${resp.status}) Second Brain sync completato:`);
    console.log(bodyText);
}

main().catch((err) => {
    console.error(`ERRORE second_brain_sync: ${err?.message || err}`);
    process.exit(1);
});

// Summarises the web app's OpenAI usage log (logs/openai-usage.log) and estimates the spend.
// This covers only calls from this app; tools/voice-smoke keeps its own log. The estimate is not the
// sponsor project's real balance: check the OpenAI usage dashboard for that.

import { existsSync, readFileSync } from 'node:fs';
import { usageLogFile } from '../lib/server/demo-backend.ts';
import type { UsageEntry } from '../lib/server/openai.ts';

const STARTING_CREDIT_USD = 30; // sponsor credit per PROJECT_CONTEXT.md / AGENTS.md
// USD per 1M tokens, Standard tier, from https://developers.openai.com/api/docs/pricing (checked 2026-11-28).
const PRICES: Record<string, { input: number; cached: number; output: number }> = {
  'gpt-4.1-mini': { input: 0.4, cached: 0.1, output: 1.6 },
  'gpt-4o-mini': { input: 0.15, cached: 0.075, output: 0.6 },
  'gpt-5.4-mini': { input: 0.75, cached: 0.075, output: 4.5 },
  'gpt-5.4-nano': { input: 0.2, cached: 0.02, output: 1.25 },
  'gpt-5-nano': { input: 0.05, cached: 0.005, output: 0.4 },
};

const file = usageLogFile();
if (!existsSync(file)) {
  console.log(`No usage log yet at ${file}. No OpenAI calls have been recorded by the web app.`);
  process.exit(0);
}
const entries = readFileSync(file, 'utf8').split('\n').filter(Boolean).map(line => JSON.parse(line) as UsageEntry);

let spend = 0;
let incomplete = false;
const groups = new Map<string, UsageEntry[]>();
for (const entry of entries) groups.set(`${entry.model} ${entry.purpose}`, [...(groups.get(`${entry.model} ${entry.purpose}`) ?? []), entry]);

console.log('model / purpose            calls  failed  input  cached  output  avg ms  est. USD');
for (const [group, list] of groups) {
  const price = PRICES[list[0].model];
  const input = list.reduce((total, entry) => total + (entry.inputTokens ?? 0), 0);
  const cached = list.reduce((total, entry) => total + (entry.cachedInputTokens ?? 0), 0);
  const output = list.reduce((total, entry) => total + (entry.outputTokens ?? 0), 0);
  const missing = list.filter(entry => entry.inputTokens === null || entry.outputTokens === null).length;
  if (missing > 0 || !price) incomplete = true;
  const cost = price ? ((input - cached) * price.input + cached * price.cached + output * price.output) / 1e6 : 0;
  spend += cost;
  const latency = Math.round(list.reduce((total, entry) => total + entry.latencyMs, 0) / list.length);
  console.log(
    `${group.padEnd(26)} ${String(list.length).padStart(5)} ${String(list.filter(entry => !entry.ok).length).padStart(7)} ` +
    `${String(input).padStart(6)} ${String(cached).padStart(7)} ${String(output).padStart(7)} ${String(latency).padStart(7)} ` +
    `${price ? cost.toFixed(4).padStart(9) : '  no price'}${missing > 0 ? `  (${missing} calls without usage)` : ''}`,
  );
}
console.log(`\nEstimated spend from this log: $${spend.toFixed(4)}${incomplete ? ' (incomplete: some calls had no usage or price)' : ''}.`);
console.log(`Estimated remainder of the $${STARTING_CREDIT_USD} sponsor credit, counting only this log: $${(STARTING_CREDIT_USD - spend).toFixed(2)}.`);
console.log('Voice tests and other users are not included. Check the OpenAI usage dashboard for the real balance.');

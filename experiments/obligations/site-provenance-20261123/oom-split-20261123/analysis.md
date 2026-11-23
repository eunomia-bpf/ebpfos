# Retained real-fix replay after the original guest OOM

Question: obtain completion records for the 147 direct loads left incomplete
in the original 168-entry Native guest, without changing the retained programs
or verifier settings.

Jobs 2261–2273 use the selection in selection.json: twelve entries per guest
for batches 00–11 and three for batch 12. Every guest retains 6144 MiB,
four vCPUs, four load workers, the 60-CPU-second per-load budget, log level 15
and the 16 MiB log buffer. The same frozen c6426300d8 Native image, BTF,
attach targets and retained objects are used. No program is invoked.
Each job had a successful CLI dry run. Queue source is f468fcc76a.

| Population | Entries | Recorded result |
| --- | ---: | --- |
| Previously incomplete real fixes | 147 | 16 verified, 61 rejected, 46 load_infrastructure, 24 incomplete |
| Retained inet_init_ehash_secret provider, job 2275 | 1 | verified, full normal log15 capture |
| Original-self regression, job 2274 | 2098 | 2098 accepted by the standalone reporting checker |

All fifteen queue jobs succeeded. This is distinct from their per-entry
verdicts. Batches 03 and 05 still contain guest OOM messages (six and three
recorded kills respectively); both guest launch receipts are zero. Some
other missing direct loads have ordinary loader infrastructure receipts,
including EINVAL. The 24 incomplete rows remain unknown, rather than
verifier refusals. Original normal missing receipts (148) and the selected
direct incomplete population (147) have different definitions.

delivery/batches transports thirteen replay plans, original origins and
objects, all verdict rows, exact instruction/func-info/line-info/BTF buffers,
full verbose logs, normal load rows, kernel logs, memory records, serial and
output archives, launch/export receipts and replay worker logs.
delivery/provider contains the same evidence for the single provider;
delivery/self contains the complete 2098-row versions.csv and report.json.
The transported-files.json files map every transported file to its original
path, byte size and mtime_ns. Compression preserves full content.
jobs.json in each delivery retains all fifteen original requests, trials,
source commits and worker CC/LD/AR counts, all 0/0/0. These commands invoke
no make or producer; no new image or tool is built. Transport-only jobs
2276–2280 use the existing host report reader (6a8f004c79 and 1be6a8e3e9).

The earlier followup-phobos-20261123 delivery contains the three original
projection/current-admission/patch records. VERIFY owns the interpretation
of these records. Self acceptance is a reflexive inheritance control, not
a proof that changed versions are safe. No paper files were edited.

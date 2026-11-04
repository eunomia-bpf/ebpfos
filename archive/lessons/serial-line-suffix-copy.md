# Repeated line splits copied the remaining serial buffer

The [October27 V serial replay and CSVs](../../experiments/v-linking/serial-scale-20261027/analysis.md) exercises a host keyboard observer on retained output from the large F1 run. The observer split off one line at a time, copying the unprocessed suffix on every iteration. Many completed lines in one callback therefore caused repeated copies of the same bytes.

The observer now splits the batch once and carries its incomplete final line. Three regression cases preserve fragmented firmware-prefixed readiness, event order through large export batches, and refusal of an unknown completed mode. No kernel code, source workload, event sequence or verifier budget changes.

The [paired host samples](../../experiments/v-linking/serial-scale-20261027/host-parser.csv) retain identical requests and partial tails on 1/2/4-MiB prefixes. The 4-MiB sample takes 1.460s before and 0.258s after. Replaying the full 272,069,879-byte transcript in 64-KiB chunks preserves all 66 requests and empty tails, taking 2.411s/1.844s. These single host samples use fake QMP and include receipt writes and gzip where recorded. They establish neither Linux execution nor whole-run or per-call speed. Original callback batch boundaries were not recorded, so the earlier host delay is not attributed entirely to this loop.

When a serial observer becomes expensive, inspect work per completed batch as well as bytes received. Keep partial records and exact event ordering in the controls. Raw input prefixes, complete source snapshots and receipts remain in `results/v-serial-scale-20261027/`; the full input remains in the recorded preceding run.

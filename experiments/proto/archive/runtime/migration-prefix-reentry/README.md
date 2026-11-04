# Restarting an unfinished migration prefix

**Question.** Is a busy-tag check sufficient to restart a split field
migration from its beginning after the first step overwrote a source field?

**Setup.** A 40-byte counter/marker record is claimed busy. The prefix
saves its counter in a 16-byte journal, replaces the old counter word with
the marker, records phase 1 and returns. A CPU-1 read defers while busy.
Re-entry either resumes at the suffix, repeats the prefix with a busy-tag
check, or additionally checks its saved phase. The suffix uses the saved
counter and publishes ready. Sixteen trials per policy plus unchanged
controls execute separate invocations of one admitted TC program. A separate
native Linux KVM guest runs the same C operations on fixed records.

**Result.** All 16 restarted prefixes per guest pass the busy check but
overwrite the saved counter with the marker. Following reads, writes and
final counters are wrong. All 16 suffix-resume and 16 phase-check controls
preserve subsequent reads, writes and final state of the unchanged control.
Native and stock JIT match
128 combined trials and 2,816 state rows: 544 source entries, 128 writes,
192 reads, 80 prefix calls and 48 suffixes per guest. All 64 stock loads
admit; unexpected execution errors and recursion misses are zero.

**What it teaches.** Busy distinguishes unfinished migration from ready
data; it does not identify which source fields have already been consumed.
Re-entry needs the saved progress and original values. These ordered calls
do not establish recovery from interruption inside the prefix itself.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [maps](maps.csv), [layouts](layouts.csv),
[admission](admission.csv), [attempts](attempts.csv) and
[extended lesson](../../../../../archive/lessons/migration-continuation-replay.md).
Compressed raw: `results/proto-migration-prefix-reentry-20261011-02/`.
The preceding attempt, `results/proto-migration-prefix-reentry-20261011-01/`,
failed to build because a helper header was outside the include path; no
guest ran. Both attempts' compressed evidence is retained and untracked.

```sh
python3 experiments/proto/archive/runtime/migration-prefix-reentry/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-prefix-reentry/extract.py --run results/NEW-RUN
```

The published extract also records the failed attempt through
`--failed-run results/proto-migration-prefix-reentry-20261011-01`.
C is fixture input; C++ controls libbpf's C API; Python builds, runs and
extracts. This is explicit migration/continuation code, not a compiler pass
or generated migration. No product, image, kernel or verifier changes are
made; canonical IR, BTF and images are not copied.

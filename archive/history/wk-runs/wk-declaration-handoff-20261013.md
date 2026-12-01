# Native declaration repair for the next boundary

Raw observer: `results/wk-20261013T025513Z/declaration-handoff-readback.json.gz`
and `declaration-handoff-readback.py.gz`. [CSV](wk-declaration-handoff-20261013.csv).
P's original receipts remain in `results/p-native-declarations-20261013/`.

P commit `2ae9fe284` is pushed. Its [repair and CSVs](../../../experiments/p-asm-files/native-declarations-20261013.md)
preserve existing `.ksyms` sections, debug prototypes and contracts through both
extractors. The readback reproduces 179 affected callers and 215 restored
declarations, with zero LLVM instruction differences. These are the completed
old-run callers; no new caller admission or closure gain is inferred.

The recorded balanced-IRQ family has 4,096 matching compiled observations and
1,024 separate native cases. All four saved guest receipts complete and report
host reclamation. The candidate's actual KVM command uses the queued
`55dc6d5a6721` image. The broken-object open refusal and initial harness/setup
failures remain in P's analysis and raw; earlier object opening is distinct
from reaching verifier checking. The generic repair adds no native entry,
prototype, placeholder, KOperation or verifier exception. P also updated the
existing [native-import lesson](../../lessons/native-imports.md) in its commit.

WK starts no guest for this readback. The active run keeps recipe
`80d5401cc09f`, image `11d33b167c3e`, four CPUs/4096 MiB and unchanged limits.
The sole watcher's next source snapshot picks up this pushed repair after
the completed audit, along with other workstreams' changes. The queued 116-import
image stays unchanged. Full-run own-body and BusyBox admission deltas remain
pending; existing headlines stay 2,905 closure-complete and 55/1,012 BusyBox paths.

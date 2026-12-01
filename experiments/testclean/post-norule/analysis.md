# Production verification after refusal removal

Question: does the existing production compile/load/execute function check
pass on NORULE's completed minimal kernel?

Setup: run the existing `make kvm-test` function check with the current shared
compiler/test sources and a retained copy of NORULE's built image. The guest
uses2048MiB. The owner build receipt is
`experiments/norule/2026-11-04/result.json`; its reported base is3f609d32da.
The actual guest identifies itself as Linux7.1.8, build7, compiled with
Clang/LLD18. The automatic function receipt records the repository's observed
start/end commits and foreign drafts. This is not a clean-source identity
claim for the kernel or the compiler tools.

| Check | Result | Evidence |
|---|---|---|
| Existing production compile/load/execute function | Pass,205.634554s function protocol;270.22s pytest including collection/startup | results/test-20261105T002641Z/junit.xml and normalized function receipt |
| Actual guest loader and native/compiled output | Exit0; native and tagged paths both return7 | default-scope-compiler/run/{status,results.csv}.gz in the same raw run |

The check uses production extraction, entry generation and BPF compilation.
The tagged program loads through the normal verifier and executes against
the native producer/consumer oracle. The plain arm does not load in this
run. No rule was added or restored to obtain the result; the test and loader
were not changed. This is an integrated post-deletion verification check,
not qualification of each intervening workstream commit.

Limits: the image is retained from the owner build, while host tools use the
shared working sources. Foreign drafts remain explicit in the receipt. The
result does not establish fresh rung Source/export/AOT acceptance, a complete
runtime transaction, all-copy live replacement, admission gains or a new
measurement. Earlier receipts retain their original input scopes.

Conclusion: the verification-function result passes on this NORULE image.
The receipt plugin refreshes the generated function table; TEST does not
write generated verdicts manually. Actual commands, logs, guest output and
compiled inputs remain under `results/test-20261105T002641Z/`. The normalized
receipt is `results/function-checks/2026-11-05T002812.920900+0000/a06011d1293bebc3.json`.
Own test work is terminal; only this run's scratch is retired. No failure
handoff is needed for this passing check.

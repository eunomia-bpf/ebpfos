# Eval host tests, 2026-10-27

After ORGC/STOP and ORGE/STOP appeared, ORGT moved eval host controls to the
root pytest configuration and removed their per-file runners. A local pytest
setup selects the same module names that the command-line libraries use, so
cache exceptions and mocks refer to the modules actually executing. The
native-storage and native-initializer controls build their existing LLVM
readers from source instead of requiring manually supplied environment paths.

The final full eval run passed **904 tests and 148 subcases**, with no skips.
The result-codec and retained-body receipt controls were then converted from
script helpers into two pytest cases and passed separately.
These are host diagnostics, including synthetic orchestration tests; no KVM
execution or verifier admission is claimed. Earlier runs exposed missing
scope-preparation files in synthetic repositories, older result/report
formats, stale recovery-log names and a missing report-only CLI default.
A census-supervision mock used the wrong import name and hung until corrected.
The test logs are regenerable diagnostics under `/var/tmp/orgt/`.

Reporting controls now check retained CSV counts and explicit pending claims
instead of requiring detail that moved out of the short status caption.
Synthetic cache pipelines inject their stages through the current `stages()`
interface. Two source-body-only assembly subcases were removed: the product
now prepares retained compiled objects and providers. Independent terminal
restore, corrupt-blob recovery and compiled-provider controls remain. Every
deletion and repair is recorded in [the CSV](2026-10-27-orgt-eval-tests.csv).

Before this framework commit, the saved final-codegen replay retained all
3,388 available compiled names in the frozen 3,707-name list and all 1,997
names in the latest list, with zero changed outputs. The old list's 319
failures from earlier compiler stages remain explicit. The
[frozen replay CSV](2026-10-27-orgt-framework-frozen.csv) also records the
historical 1,465-name comparison. This replay is not a fresh full compiler
pipeline, admission run or binding result.

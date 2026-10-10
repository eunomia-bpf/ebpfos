# A shared helper search path selected the wrong audit module

The [counter-direction prototype](../../experiments/proto/loop-counter-direction/README.md)
finished all eight stock KVM loads and 32,768 matching native comparisons,
then host postprocessing raised `FileNotFoundError` for `summary.json.gz`.
The guest archive and prototype's `results.json.gz` were already complete
under `results/proto-loop-counter-direction-20261010/`.

The runner prepended `experiments/wk-whole-kernel/` to `sys.path` to import
its transport helpers, then imported `audit` by name. That selected WK's
`audit.py`, which expects WK's report layout, instead of the prototype's
local `audit.py`. Byte compilation did not detect the runtime lookup error.
No whole-image batch ran; the erroneous call only tried to read a report.

The repair loads the shared helper file explicitly with `importlib.util`
without changing module lookup for local imports. The preceding
[counter-width runner](../../experiments/proto/loop-counter-width/run.py)
had the same newly introduced pattern and was repaired too. Its original
measurements had used the local audit directly; no prior KVM result is
reclassified. Both repaired runners' imported audits were invoked against
their saved archives, and final/original sources and recovery observations
remain compressed. No guest program changed or guest run was repeated.

Import search order can change which report code runs without a syntax
error. Load the intended shared helper explicitly and validate the actual
postprocessing path against the saved observations. A host report failure
does not turn successful guest loads into verifier rejections. This lookup
collision differs from [duplicate main-module state](python-main-module-state.md).

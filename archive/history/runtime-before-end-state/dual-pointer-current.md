# Typed entry retry on the current BusyBox image

The whole-kernel runner now exposes `--entry-mode dual`: one generated object
has the existing synthetic syscall entry and a BTF-typed
`fentry/<function>` entry. The guest loader tries syscall admission first and
uses the typed entry if it fails. The mode snapshots the committed F and
prune passes independently from the older P/U revision. It checks that the
emitted object retains a typed entry; a frozen prune pass was observed
dismissing that entry during this run.

The generic selector in `archive/experiments/f-per-function/select-typed-retries.py`
chose all 77 compiled functions whose current first failure was
`verifier_invalid_access` or `verifier_pointer_type`. The selected names are
the `--function-file` for dual mode; no function-specific rewrite was made.

| Matching-image 999-function set | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Baseline after dynamic memset | 251 | 81 |
| With typed entry retry | 251 | 82 |
| Change | **0** | **+1** |

All 77 retries emitted BPF and were loaded in two real four-vCPU KVM guests;
both reached `F_GUEST_END` (40 and 37 cases). `can_vma_merge_right` was the
only new admission. The other 922 rows and earlier admissions were retained
from `results/r-dynamic-memset-20261003/coverage.tsv`, yielding the combined
999-row table. The image SHA-256 is
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
Compiler: Ubuntu LLVM 18.1.3. The stock kernel verifier and its limits were
unchanged. A separate one-function KVM run through the runner's new `dual`
mode admitted the same function; its object SHA-256 matched the cohort object
(`5319b7e159dd0e581846631efcfab6441443a50ec7b3d452541493cd7d815eb4`).

Raw coverage, selection, compiler logs, compressed guest consoles, and the
one-function integration run are in `results/r-dual-pointer-20261003/`.
These are load admissions of copied bodies, not attached or composed
BusyBox execution. Arena compat isolation is not verification.

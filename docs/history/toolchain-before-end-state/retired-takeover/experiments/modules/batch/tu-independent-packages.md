# Method packages after whole-TU failure (2026-10-02)

The batch driver now attempts a generated method package for each non-fixture
candidate even when its whole translation unit fails diagnostic BPF object
codegen. The `tu_compile` and `package_compile` columns remain independent;
null_blk already demonstrated why the whole-unit result cannot decide method
packageability.

Direct runs through the batch package function built `loop_ctl_fops` and
`misc_fops` from unchanged source in the current shared build. Each package
contains the imported `noop_llseek` method (mask `0x80`) and no unresolved
ELF imports. Their earlier whole-unit BPF objects failed codegen. Raw package
commands and logs: `results/m3-batch-tu-independent-20261002/`.

Neither package was loaded or taken over. Loop control disables seeking on
open; misc replaces its file ops on open. The live batch count remains 6/19
source-derived and 5/19 generated-only. No effects, arch headers or driver
implementation lines were added. The committed `coverage.tsv` retains its
prior full KVM run; a future coherent full batch run can refresh it.

# Compiler test framework, 2026-10-27

ORGT started edits in componentizer and eval only after both workstream STOP files
were present. Python host tests use the root pytest configuration. Compiler
regression helpers have no per-file runners or import-time test execution;
they are registered under LLVM lit and FileCheck. Ownership IR controls use
the same lit suite. The CLI options inside helpers describe test inputs, not
separate test launchers.

The deletion and repair records are in [the compiler CSV](2026-10-27-orgt-compiler-tests.csv)
and [the ownership CSV](2026-10-27-orgt-ownership-tests.csv). Removed cases
cover the retired checked compile mode, private text routing, the old ioctl
entry-layout extraction and removed variadic passes. Negative tests proving
that retired passes cannot be re-enabled remain live.

Shared fixture repairs include the kernel libbpf include path and PIC static
library, the assembly batch plugin build define, current result metadata,
and one Python module identity for the eval cache and its exceptions. LLVM
instruction assertions match instruction lines instead of unrelated metadata
strings. Existing native differential checks remain host diagnostics.

Tests needing original kernel/source artifacts or archived compiler versions
are explicit input-dependent lit cases. Their missing inputs are recorded in
the case registry and may be supplied through `COMPILER_TEST_CONFIG`. An
unsupported case is not a pass. No archived baseline is fabricated from the
current compiler. These host checks do not establish verifier admission or
whole-image execution.

The original audit's exact 25 failing scripts are listed in
[the per-script decisions](2026-10-27-orgt-original-25.csv): 23 live regressions
pass, and two tests of removed passes are deleted. The complete current
compiler-root suite passes all 38 cases. Current regressions use named stock
LLVM controls or direct assertions; they do not require an archived compiler
to reproduce a historical bug. Original historical comparisons elsewhere
still require their original inputs. The original eleven host failures have
[one decision each](2026-10-27-orgt-original-host.csv); obsolete source-only
assembly subcases are deleted and live controls pass in the eval run.

The unified host run also exposed a linker check that rejected selected public
strong version bodies because relocatable LLD output did not mark them final.
The weak source still requires both prevailing and final resolution. Public
strong versions must win the actual link, but do not require the weak-source
final flag. All six native image-version controls and five resolution subcases
pass, including rejection when a later strong definition replaces the weak
source. This changes a host link check only; it adds no call-path operation.

Before publication the saved final-stage replay again covered both frozen
in-place name lists. All 3,388 available compiled members of the old 3,707
names, all 1,997 current names and all 1,465 historical names have byte-identical
objects and match the recorded objects. The old 319 earlier-stage failures
stay explicit. [CSV](2026-10-27-orgt-compiler-frozen.csv). This uses the saved
compiler and lowered inputs through the current shared compiler command;
it does not rerun earlier passes, verifier admission or entry binding.

The final unified guest command was `make kvm-test
PYTHON=/var/tmp/orgt-venv/bin/python
KERNEL_IMAGE=/workspaces/canonical/rt-source-refresh-20261018-01/bzImage
RUN_ID=orgt-unified-kvm-20261027`. With 15 GiB available before launch, it
passes seven real KVM cases in 117.49 seconds: BusyBox pipeline/file I/O,
BPF load/run returning 42 plus rejection of an uninitialized R2, both upstream
may_goto probes, and poweroff/timeout/controller-death lifecycle controls.
Fourteen cases need prepared inputs and are skipped, including newly added
component/entry fixtures; a skip is not an execution result. Raw command
arguments, observations and serial output remain untracked in
`results/orgt-unified-kvm-20261027/`.
[Guest extract](2026-10-27-orgt-unified-kvm.csv). No whole-image execution or
new kernel admission count is claimed.

The migration itself needed two corrections. Reindenting whole Python source
ranges changed multiline fixture strings, which made one metadata mutation
silently miss its intended line. Literal token contents are now preserved.
Five imported helpers also retained nested `__main__` guards: their completion
markers did not exercise the guarded assertions. The guards are removed and
the real pass arguments are registered. All five now execute; the source-loop
control checks current 2/4-bit bounds for three small finite loops rather than
requiring their older exclusions. Earlier empty executions are not coverage
credit. These are recorded in the existing collection/fixture lessons.

A separate matched-source diagnostic ran 75 of the broader failed helpers
from commit `ab1b86be5f7485a877a256f475051ef264addee4` with the current supplied
tools: 54 fail, 20 pass and one original static-call helper times out at 300
seconds. This is a control for wrapper/setup errors, not an archived compiler
experiment. It identified the literal mutation defect and wrong tool wiring;
those controls pass after repair. The
[per-helper control CSV](2026-10-27-orgt-original-helper-controls.csv) retains
all outcomes, including the timeout. Raw controls, the initial broad lit
attempt, corrected focused runs and final command output are retained under
`results/orgt-framework-20261027/`. The initial broad attempt includes setup
failures and a wrapper deleted while that run was active; its 343 passes,
89 failures, one unresolved case and 259 unsupported cases are not a compiler
regression delta.

The host tools are Ubuntu Clang/LLVM 18.1.3 and the selected kernel-source
libbpf. Python is 3.12.3, pytest 9.1.1 and lit 23.1.4. The full host command
passes 2,197 tests, with two explicit missing-input/tool skips and 21 guest
cases deselected. Its initial run's retired memory-hook failure and two
weak-resolution subcase failures remain in `host-initial.log`.

Two further live prepared-input KVM controls, protocol loops and type-level
write authority, are moved from per-file `run.py` commands into pytest guest
cases. The same `GUEST_CONFIG` supplies their existing arguments. Their
original driver assertions remain; neither case is executed without its
prepared image(s). Both are collected and skipped explicitly without inputs.
The shared guest target includes these directories, and their READMEs use
that target. The later full lit run also finds the removed file-view fault
classifier test; it is deleted with its reason recorded in the compiler CSV.

After adding the two prepared-input guest directories, the final shared target
runs again with `RUN_ID=orgt-final-target-kvm-20261027`: seven real KVM cases
pass in 79.91 seconds, and seventeen prepared-input cases are skipped. One
additional missing-input case was added by another workstream during this work.
Raw output remains in `results/orgt-final-target-kvm-20261027/`; the
[final guest CSV](2026-10-27-orgt-final-kvm.csv) records all seven results.
The fully corrected compiler-root suite is rerun and passes all 38 cases;
that final run includes the binding assertions previously bypassed by a guard.

## Full suite result

`make test` passes its host half, then returns failure from lit. The complete
lit attempt takes 1,260.49 seconds and reports 388 passes, 46 failures and
250 input-dependent unsupported cases. The final three fixture repairs pass
in the failed-case rerun; the removed file-view fault test is deleted.
The remaining 42 failures are kept as failures, with no XFAIL or exclusion.
Forty-one also fail with the original helper source and supplied current
tools; the original static-call helper times out instead, so its earlier
verdict is unknown. This task fixes the named original 25-script audit;
the wider suite is not green. [Every remaining failure](2026-10-27-orgt-remaining-compiler-failures.csv),
[ranked areas](2026-10-27-orgt-remaining-compiler-classes.csv),
[all final counts](2026-10-27-orgt-results.csv).

| Test area | Remaining failures | Original failures | Original timeout |
| --- | ---: | ---: | ---: |
| idioms | 27 | 27 | 0 |
| native_set | 8 | 8 | 0 |
| whole_kernel | 3 | 3 | 0 |
| component_link | 1 | 1 | 0 |
| plan | 1 | 1 | 0 |
| ownership | 1 | 1 | 0 |
| static_calls | 1 | 0 | 1 |

These are host compiler-test diagnostics, not whole-image failure or admission counts.

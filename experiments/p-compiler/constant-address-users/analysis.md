# Rebuild shared LLVM constants during address import

## Question

Can the shared native-function address importer package constant expressions
and tables without corrupting LLVM state, while retaining the original-entry
address repair needed for rung-1 AOT export?

## Setup

TEST reported a production priority-A regression in
`test_rung_source_compiles_and_loads[1]`: all-root packaging stopped before
KVM with allocator corruption in `acpi_mp_setup_reset` and a segmentation
fault in `common_cpu_up`. Its controlled comparison uses identical retained
lowered IR: the earlier IMAGE lazy packager succeeds, while the `43df0040b1`
packager selected by `1495fb11bc` aborts or segfaults. TEST retains those
commands/results under `results/test-20261101T003413Z/`; the production failure
is `results/rung1-minimal/self-address-repair/1-status.json`.

The regression is in COMPILER's original-entry address extension. It collected
operand `Use` pointers and called `Use::set` directly, including operands of
shared LLVM constants. LLVM uniques those constants; their replacements must
rebuild affected constant users. Neither real failing body takes its own
address: declarations held in shared tables and nested expressions expose
the same bug. This recurs despite the existing SECTION constant-replacement
lesson, and the original successful self-address fixtures did not catch it.

The existing `importNativeFunctionAddresses` implementation now uses LLVM's
`Value::replaceUsesWithIf` for each original spelling and alias. One predicate
preserves structural alias/ifunc/block operands and direct calls, both when
finding address uses and replacing them. LLVM handles constant rebuilding.
Original-entry names/relocations, private function references and the trusted
fallback policy remain intact. No new runtime instruction, wrapper, entry
filter, native classification or compiler pipeline is introduced.

The existing source-import test item is extended with repeated pointer-to-int
constant expressions shared between initializers and instruction users. The
recorded 43df producer crashes on this reduced fixture. The corrected complete
source-import module passes. No unit item is added.

Real source inputs are pinned from TEST's retained failures, with no source
compile replay. The repaired packager emits both through the unchanged
modified upstream LLVM 18.1.3 backend. The existing production exporter then
loads/exports them in their original matching Linux 7.1.8 #32 guest, October31
01:16:31 UTC, using the same native object/configuration/export driver, host
CPU and 2048 MiB; available memory exceeded the repository requirement before
launch. The compiler build uses shared working dependencies, not a clean HEAD
cohort. [config.json](config.json) records exact tools, commands and input hashes.

## Results

| Check | Result | Raw evidence |
|---|---|---|
| TEST's prior/final producer comparison on actual retained inputs | Prior succeeds; 43df aborts/segfaults | `results/test-20261101T003413Z/results.json` |
| Reduced existing test with frozen 43df producer | Reproduces SIGSEGV | `results/asm/address-constant-before-unit.log` |
| Corrected source-import test module | Pass; original-entry, declaration, alias, private/direct, structural and literal-name behavior retained | `results/asm/address-constant-unit.log` |
| Actual `acpi_mp_setup_reset` and `common_cpu_up` inputs | Package, LLVM verification and BPF emission pass | `results/asm/address-constant-actual-prepare.log` |
| Actual matching-guest load/export of both failing bodies | Pass in trusted tier; original verifier -13 remains visible, JIT/export error is zero | `results/asm/address-constant-kvm/run-output.tar.gz` |
| Original `do_restart_poll` self-address behavior | Correct symbol import retained; identical complete ELF, successful actual export reused from cache | `results/asm/address-constant-identity-retry.log` and KVM manifest |
| Independent TEST rerun of original failure inputs | Package, LLVM verify, BPF emit and fresh Native32 KVM load/export pass; same trusted-tier scope | `results/test-20261101T004859Z/` |
| Complete retained all-root preparation with existing reuse path | Packaging stage passes; successful earlier preparation retained | `results/rung1-minimal/constant-use-repair/1-status.json` |
| Executable BPF sections and native sequence records of real failing bodies | Identical to successful earlier packager outputs | `results/asm/address-constant-identity-retry.log` |

[results.csv](results.csv) retains the verdicts. The actual fresh guest contains
only the two newly repaired bodies; the exporter reuses the byte-identical
poll object from its earlier real KVM export. The fresh guest takes 9.23s.
All retained kernel bodies are loaded/exported, not invoked.

An attempted AddressSanitizer diagnostic build could not link because the
installed Clang lacks its sanitizer runtimes; no sanitizer trace is claimed.
The first instruction-identity helper used the ELF reader's default x86
machine check on BPF input; the corrected helper uses that existing reader's
BPF machine option. Both setup failures remain in raw logs, without test or
execution credit.

## Limits

This repairs the reported packaging crash class, not completed whole-rung
admission or boot. No full-source replay, function selection in production,
coverage measurement, full test suite or native-workload differential was run.
The actual ordinary verifier refusals remain trusted-tier outcomes. The
successful instruction comparison establishes these retained inputs, not all
LLVM constants. Block-address and ifunc unit controls validate IR only.

The later all-root continuation passed packaging with the existing reuse
path. A separate singleton recursive-call JIT defect remains in Native32's
retained actual export despite successful export status. TEST's matching
Native49 check confirms the repaired call target; matching source compilation
and its production continuation remain unfinished. The
[current handoff](../measure-handoff.md) identifies those inputs. The earlier
focused Native32 constant-user results are not evidence against this separate
observed call-target defect.

## Conclusion

The generic importer once again lets LLVM rebuild shared constant users.
Both real rung-1 packaging failures now package and emit successfully and
load/export in the original matching KVM guest. The original-entry address
repair remains intact. Complete preparation subsequently passed through the
existing `--reuse-prepared` path without discarding successful outputs.
All-root export and matching AOT boot remain pending on a cohort containing
the separate recursive-call repair.

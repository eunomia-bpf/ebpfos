# Original SHA source differential — regression evidence

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing large scalar mux → CFG repair (`72ceeb15`) | **0 new independent globals; WK pending.** Original `sha256_blocks_generic` emits with 456-byte maximum body stack offset. Fixed one/two-block static caller-context controls admit: **7,211/14,287** processed instructions, `stack depth 8+456+0`. Global-BTF object rejects: **-E2BIG**, `BPF program is too large. Processed 1000001 insn`. | **256/256 original-source results match**, separate four-vCPU native/BPF Linux KVM guests. One/two blocks, 128 deterministic cases each; all 32 state bytes compared, all 160 state/input request bytes unchanged. |

[Verdicts and every compared output](sha-source-control-20261010.csv).
This is a scoped check of the already repaired SHA body, not a new compiler
rule or independent admission for arbitrary block counts. The wrapper fixes
one or two blocks; it does not rewrite the body. Native canonical IR executes
as native userspace code inside its own Linux guest. The BPF guest executes
the previously pipeline-prepared canonical body and its compiled read helper.
No native imports or whole-image batch. No performance or SHA-vector proof.

Inputs: source SHA `4cad50b72725a0d308e7371245f8fd4e35743040373a3c736fffa38f540f1399`,
read from WK's existing compressed single-function blob; prepared BPF unit
from `results/u-sha-stack-regression-20261010.tar.gz`,
`payloads/linear-switches.assembly-requirements.bc` (SHA `f9af0808d76edd6fbd08de68b45b9731e31cdd8ab59bf2f511afbf8cb82a2ae2`).
LLVM **18.1.3**, BPF **v3**. Canonical stock image SHA `b068d04e…cba3`
loads the controls; existing canonical-configuration L1 image #32 SHA
`fefd5968…b0b8` executes them with stock verifier rules/limits unchanged
(syscall test-run moved unchanged into BPF core). Each guest reports four CPUs.
Final static objects: `b4ad506c…d651` / `59d70d17…a76b`; global object
`7c24a371…4505`. Full hashes and commands are retained in raw.

Failed setup is retained: reversed physical packet argument order caused
`R1 invalid mem access 'scalar'`; missing call locations and a cloned compile
unit caused LLVM to discard BTF. The existing debug-scope rebasing utility
repairs the latter. Two metadata-free admissions are **not** the final typed
controls. Looking up the source name instead of WK's encoded BTF name then
stopped before load (`SHA_BTF_MISSING`). Final logs report root linkage **0**
(static) and **1** (global). Earlier verbose global attempts overflowed the
8-MB log buffer (`-ENOSPC`); statistics-only retry retains the actual
`-E2BIG` terminal verdict, with no budget change or metadata fallback.

Raw: `results/u-sha-source-control-20261010.tar.gz`, retained `summary.json`:
all failed attempts, exact final C++ controls, small derived units/objects,
command history, per-guest launch scripts, serial output and verifier logs.
Canonical IR/BTF/images are referenced in place. [C++ wrapper](../../tests/scalar-switches/sha_prepare.cpp),
[control](../../tests/scalar-switches/sha_control.cpp),
[guest orchestration](../../tests/scalar-switches/sha_guests.py).
Build invocations are in raw `commands.json`; the final scope-fixed preparer
uses `llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter transformutils`.
The final control links canonical `libbpf-current-cc0b.a`, `-lelf -lz -lzstd`.
After preparation, `opt-18 -passes=verify` and `llc-18 -march=bpf -mcpu=v3 -filetype=obj`
produce the objects. Replay `sha_guests.py --work <built-controls> --out <new-run>`
with `--canonical /workspaces/canonical/20261006-2d3e88d9f/image.bzImage`
and `--l1 .build/u-endstate-kernel/arch/x86/boot/bzImage`.

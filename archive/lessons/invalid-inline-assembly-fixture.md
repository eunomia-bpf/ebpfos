# Invalid assembly constraints stopped a census fixture

A hand-written LLVM fixture can fail its own assembly constraints before the intended compiler analysis runs. That failure does not establish a limitation in Linux lowering or stock BPF admission.

## What happened

On 2026-10-06, the 8a6a710a assembly-output round recorded an initially invalid fixture constraint order, corrected it and retained the host diagnosis in `results/m2-idiom-memory-outputs-20261006.tar.gz`. The committed fixture’s mixed-output case uses `=r,=*m,r,*m,~{memory}`. Its test runner invokes LLVM verification before the census and compares normalized IR before/after. The corrected round passed 29 host fixtures; it executed no new KVM run. The report does not preserve the initial invalid sequence in the committed fixture, so this review does not invent that sequence or an exact error string. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

The October 5 import-ABI work encountered the same invalid-input trap before the assembly census. [bf682ddf](https://github.com/eunomia-bpf/ebpfos/commit/bf682ddf3102cea9be92b1d92defa378f4a4b185) explicitly retained malformed LLVM syntax as a harness failure. The recovered `results/lk-cpp-import-abi-20261005.tar.gz` extract preserves `before/return-abi.log` line 1 (`bad.ll:7:17: error: expected type`) and `before/NOTE.md` line 1: the synthetic return-attribute case placed `signext` before declaration metadata. Corrected input and actual Clang signed-char/byval cases were separate controls; this first parse failure was neither an ABI mismatch verdict nor successful binding. These are recovered old observations, not a new run. [Recovery analysis](../history/data/lk-cpp-import-abi-20261005.tar.gz.md), [small committed CSV](../history/data/lk-cpp-import-abi-20261005.tar.gz.001.csv).

## Root cause

The initial synthetic input violated LLVM’s constraint ordering. Inference: the intended destination-operand experiment was blocked by fixture construction, before it could diagnose the analysis under test. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

The October 5 error similarly came from the LLVM parser rather than the import comparison. That distinction is directly recorded in the retained note; no verifier rejection can be inferred from it. [Exact source observation](../history/data/lk-cpp-import-abi-20261005.tar.gz.001.csv).

## Options and trade-offs

Repairing the fixture to valid LLVM constraints is a small test-only change and preserves the intended register/indirect-output distinction. Omitting the mixed case loses the coverage needed to catch wrong argument indexing. Relaxing compiler verification or attributing the failure to stock BPF would test a different contract. Today’s generic assembly lifting still must preserve real Linux operands and pass the unchanged stock verifier; this host input repair changes neither runtime semantics nor performance. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

## Decision and rule location

For ABI controls, actual Clang-produced IR avoids hand-writing declaration grammar and supplies the configured physical attributes; it costs a small host compilation and requires separate deliberate mismatch controls. Hand-written IR remains useful for one-variable cases once it parses. Neither approach supplies stock admission, Linux execution or performance evidence. The historical [ABI handoff](https://github.com/eunomia-bpf/ebpfos/blob/bf682ddf3102cea9be92b1d92defa378f4a4b185/experiments/lk-component-linker/COORDINATION.md) chose corrected and actual-source controls without relaxing LLVM checks, fitting today's [C++ compilation design](../../docs/design.md).

The fixture was corrected and the raw failure retained. The existing LLVM verification step in the [historical runner](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/test_census.py) catches this observed input bug; it is not a new product admission gate. [AGENTS.md](../../AGENTS.md) keeps host diagnostics distinct from execution evidence. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

## Notice it early

In the [October 12 private-key control/CSV](../archive/experiments/sc-static-calls/KEY-ASSEMBLY-EFFECTS-20261012.md),
prepending `module asm` before Clang's `source_filename` failed LLVM parsing
with `expected top-level entity`. Placing it after the target triple reached
the intended analysis and reproduced the missing writer. The initial parser
failure is retained in `results/sc-key-assembly-20261012.tar.gz`; it is neither
a binding verdict nor a verifier failure.

The [callback-storage control/CSV](../archive/experiments/sc-static-calls/CALLBACK-ASSEMBLY-EFFECTS-20261012.md)
first rejected Clang's valid `internal unnamed_addr global` because its test
assumed adjacent `internal global` words. Checking the attributes separately
reached the intended missing-writer failure. Both failures remain in
`results/sc-callback-assembly-20261012.tar.gz`; the setup assertion is not
evidence about source target closure.

The [protected CALL control repair/CSV](../archive/experiments/sc-static-calls/PROTECTED-CONTROL-SCHEMA-20261012.md)
finds another incomplete synthetic input on October 12: the controller creates
an LLVM static key but supplies no corresponding BTF VAR in the standard
indirect-call image. A different fixture’s BTF had hidden this dependency.
The frozen standard control aborts at the missing binding; creating the
control’s own native schema and checking presence makes it pass with compiler
rules unchanged. A preceding LLVM JSON accessor build error and all failed
attempts remain in `results/sc-protected-coverage-20261012T094459Z.tar.gz`.
These are host test repairs, not delay admission recovery or KVM execution.

Verify hand-written LLVM input before interpreting a pass failure. Include mixed direct-register and indirect-memory outputs with the actual argument mapping, and retain failed setup diagnostics alongside the corrected test. [Assembly write detection](assembly-write-destination-census.md) records the separate census omission. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a/tools/componentizer/idioms/fixture.ll).

For a return-attribute negative, locate the first failure and compare with a real Clang declaration before claiming the ABI checker refused it. A parser's `expected type` is an input-construction diagnosis; the corrected import must actually reach the comparison. [October 5 retained failure](../history/data/lk-cpp-import-abi-20261005.tar.gz.001.csv).

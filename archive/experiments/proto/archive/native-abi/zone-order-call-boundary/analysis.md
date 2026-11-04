# Caller order bounds on the real allocation loop

One KVM run made five stock verifier load attempts: two admitted and three
rejected. No program was attached or executed. This answers whether a caller
range reaches this allocation loop under two verification boundaries. It does
not count new WK admissions or prove that a Linux caller supplies that range.

## Input and source shape

The input is the 212,572-byte selected module
`work/__zone_watermark_ok-original/driver.bc` in the already retained archive
`results/proto-core-verifier-loop-cuts-20261010/derived-work-last.tar.gz`.
It is a historical WK-lowered diagnostic unit, not a fresh product build.
Only this member is read. The canonical IR, BTF and image are not copied.
The [earlier selected-core experiment](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/README.md)
found that unrolling the three-visit inner loop alone still hit jump complexity.

The body retains the allocator's outer free-area scan and inner migration-list
scan. Its unsigned order becomes the signed outer-loop starting value; the
existing upper test is signed `order < 11`, followed by sign extension and
an incrementing loop to 11. That upper test alone does not exclude negative
signed starts across an unrestricted 32-bit argument. This describes the
lowered scalar domain, not a valid allocator request. The inner scan has a
proven maximum of three visits and an early exit on a nonempty list.

The prototype changes the artificial caller's order to `order % 11` for the
bounded controls. This creates the measured 0–10 range; it does not infer a
range from every Linux caller or insert a guard in Linux. Other scalar inputs,
including flags and highest-zone index, remain unrestricted. The archived
five-argument ABI carries zone address bits and free-page count in a mutable
16-byte scalar tail. Its three read helpers remain present. That diagnostic
entry is not a valid kernel invocation and must not run.

## Controls and measured outcome

`shape.cpp` changes only the root's linkage/debug ownership and the caller's
order operand. The first four roots have byte-identical emitted bodies,
156 eight-byte BPF instruction slots and 24 bytes of LLVM-reported stack.
Their outer and inner loop edges remain. The fifth additionally uses LLVM's
ordinary proven upper-bound loop unrolling. Its root has 170 slots, the same
24-byte stack, and retains the outer loop. No bytecode rewriting occurs.

| Object | Root verification | Caller order | Inner unroll | Root slots | Result | Processed | Total / peak states |
| --- | --- | --- | --- | ---: | --- | ---: | ---: |
| 0 | Independent global | Unknown u32 | No | 156 | 8,193-jump rejection | 323,447 | 3,854 / 3,854 |
| 1 | Independent global | 0–10 | No | 156 | 8,193-jump rejection | 323,448 | 3,854 / 3,854 |
| 2 | Static, caller context | Unknown u32 | No | 156 | 8,193-jump rejection | 323,445 | 3,853 / 3,853 |
| 3 | Static, caller context | 0–10 | No | 156 | Admitted | 2,402 | 54 / 45 |
| 4 | Static, caller context | 0–10 | Yes | 170 | Admitted | 2,015 | 62 / 55 |

The exact rejection is `The sequence of 8193 jumps is too complex.` It occurs
before the unchanged 1,000,000 processed-instruction budget: these objects
stop near 323,000 processed instructions. Maximum states per instruction are
four for rejects and six for admissions. The processed/state counts summarize
the entire load, not solely the root. Every final log has `mark_read 0`.

Named level-two logs attribute independent checks to the encoded root in
objects 0 and 1. Neither succeeds. Static objects have no independent root
check: object 2 fails in caller context, while objects 3 and 4 finish that
context and independently admit their three read helpers. Emitted BTF FUNC
linkage is global for roots 0/1 and static for roots 2/3/4; `btf.csv` retains
all 25 function records. No libbpf metadata fallback occurred. The admitted
objects contain four global functions: the entry and three read helpers.

`admission.csv` distinguishes rejected-object emitted load counts (178, 179,
178) from admitted kernel translated counts (176, 190). Those counts are not
interchangeable with the root's emitted slots. Successful JSON records retain
`errno=22`, a stale value after `rc=0`; it is not a load error. The loader's
zero process status means the measurement completed, including rejections.

## What this resolves and leaves open

The bounded static control admits the real, unchanged allocation body under
stock limits. Thus inner unrolling is unnecessary for this caller contract.
Adding it reduces processed work 2,402→2,015 but increases body size 156→170
and total states 54→62. Neither change is a runtime measurement.

The byte-identical global bounded control remains rejected. A caller bound
that works for a static callee does not automatically survive a split into
independently verified functions. A generic compiler transformation needs a
sound source fact and a way to preserve it at that boundary. This experiment
supplies neither an all-caller proof nor a new stock scalar-range contract.
It establishes no independent root admission, typed-object safety, source
execution or allocator correctness. It changes no product/kernel source,
verifier semantics, verifier budget or runtime behavior.

## Execution and raw evidence

Raw root: `results/proto-zone-order-call-boundary-20261011/`.
The successful run uses `final-corrected/`: `qemu-command.json.gz`,
`serial.log.gz`, `guest-output.tar.gz`, `loads/{0..4}.json.gz`,
`loads/{0..4}.verifier.gz` and `loads/{0..4}.libbpf.gz`. Build inputs, sources,
IR, objects, disassemblies, stack reports and compiler logs are also compressed.
The guest is canonical stock Linux 7.1.8 #10 SMP PREEMPT, build dated
2026-10-06 18:08:32 UTC, image `2d3e88d9f`, with one vCPU, 4 GiB and
`-enable-kvm`. LLVM is 18.1.3 targeting BPF v3. The loader uses the canonical
`libbpf-current-cc0b.a` through the libbpf C API. It only calls load/info APIs.

Level-two verifier logs use a 256 MiB diagnostic buffer. Actual log bytes for
objects 0–4 are 85,299,707; 85,342,090; 88,716,402; 830,426; and 569,305.
None exhausts that buffer. Logging capacity changes no verification limit.

Three host attempts failed before any KVM run and remain in this same raw root:
initial `2-shape.log.gz` aborted (-6) on replacement of a permanent debug node;
`retry/shape-build.log.gz` failed (1) assigning directly to a tracking metadata
reference; `final/2-shape.log.gz` failed LLVM verification (8) after cloning a
compile unit outside `llvm.dbg.cu`. The corrected transformer maps the existing
compile units to themselves and rebases the root's full local/retained debug
scope graph. Module verification, code generation, emitted BTF and five stock
loads then completed. No failed metadata-free load is counted as a typed one.

The first report extractor also failed after the KVM run because an ANSI
console prefix preceded the guest's `uname` line. Its source is preserved in
`extract-first.py.gz`; the corrected parser reuses the same raw output, with
no second KVM run. `attempts.csv` includes this report failure separately.

The four committed CSV extracts total 3,593 bytes, each below 1 MB:
`admission.csv` records load counts/verdicts/proof statistics;
`btf.csv` records emitted linkage; `attempts.csv` separates host/report failures
from the one KVM run; `guest.csv` records the guest, five loads and zero executions.
Their raw paths all cite this run. Compressed scratch archives retain all four
host work directories without following symlinks. Only byte-matched scratch
is retired after this analysis and these tables are committed and pushed;
compressed raw evidence remains available.

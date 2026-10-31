# Target-image KOperation binding in LLVM

## Question

Can the shared compiler bind target-image KOperation IDs and payload fields,
replacing Python edits to emitted BPF instructions (approved AUDIT-001)?

## Setup

The existing `bpf_codegen.cpp` driver and modified upstream LLVM 18.1.3 BPF
target are built in `/workspaces/asm-inputs/build`. Current shared compiler
headers are used; this is not a clean compiler snapshot. The input uses the
production `plan/koperation_emitter.h`, which now owns the same encoding for
initial lowering and target binding. The Python binding module invokes the
existing `runtime.link.pipeline.emit` boundary on retained `load.bc` with
`--koperation-bindings=CSV`. Pool preparation follows this emission. The final guest control invokes
that production image-preparation API, including its retained-object handling. There is
no BPF instruction decoder or byte editor left in that binding module.

The KVM control uses retained Linux 7.1.8+ **#10**, built October 30 at
14:56:54 UTC, with host CPU and 2048 MiB. Its actual `/sys/kernel/btf/vmlinux`
is captured by the existing guest helper. The existing image exporter and
frozen census compiler package a C entry whose operation starts with source
ID 32000; the backend binds it to that guest's `tzcnt64` descriptor. It then
adds the ordinary scalar 32000 to the operation's result. The native C oracle
returns 32008. Existing export, native-object replacement and paired execution
helpers perform the comparison; no second pipeline or kernel change is added.
Commands and exact paths are in [config.json](config.json).

## Results

| Control | Result | Evidence |
|---|---|---|
| Modified backend build | Pass | `results/asm/compiler-operation-bindings-final-build.log` |
| Retained LLVM emission with an invalid old object | Pass; compiler does not use the binary template | `results/asm/compiler-operation-bindings-unit-final.log` |
| Fixed, shifted and raw payloads; ordinary scalar preservation; malformed codec | Pass; compiler rejects the malformed input and removes partial output | Same unit log |
| Existing pool preparation and restart controls | Pass after moving pool preparation after emission | Same unit log |
| Real guest binding and JIT export | Pass; trusted export | `results/asm/compiler-operation-bindings-production-kvm/` |
| Linked AOT and native execution | Both succeed and return the expected scalar result | Same run, `compiler-operation-bindings/execution/run/` |

[results.csv](results.csv) retains focused verdicts and timings. The earlier
AUDIT [report](../../audit/2026-10-31/analysis.md) records the original Python
instruction mutation. The first updated unit attempt still used the old
binary-edit fixture; the next incorrectly destructured the shared ELF reader's
function tuple. Both failures remain raw. The corrected fixture calls the
production LLVM emitter. Early pytest invocations deselected the guest test;
only the final explicit `--guest` run receives execution credit. An initial
native32 setup stopped before boot because its BTF lacks these legacy operation
descriptors. The final control binds against BTF read from the actual guest.

## Limits

This executes a fixed scalar KOperation. Other payload codecs have object
controls, not execution proof for every operation. The prepared control guest
is a shared snapshot. No configured-image compilation, full-image boot,
coverage measurement or full repository test is claimed. Python constant-pool
BTF synthesis remains AUDIT-002 and is not repaired by this change.

Binding preparation requires an updated backend supporting the new option.
The existing CLI accepts `--codegen`; otherwise image preparation chooses the
backend beside its constant-name tool. Frozen historical binaries are not
modified in place. No runtime check, per-site helper or native exception is
introduced by the binding step.

## Conclusion

Target-image IDs and declared payload fields now resolve on retained LLVM
calls before BPF instruction selection. The shared LLVM emitter is the sole
encoder for that step. Focused units and actual KVM JIT export plus linked
native/AOT execution pass; executable-byte mutation is removed from the
Python binding path. AUDIT-001 is repaired within this focused scope.

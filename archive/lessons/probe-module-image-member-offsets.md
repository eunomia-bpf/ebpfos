# A loaded probe module read a kernel member at the wrong offset

A module can build and load against an existing image while current source
headers describe a different internal structure layout. Successful loading
and agreement on early members do not establish agreement on later members.

## What happened

On 2026-10-10 [375525a9](https://github.com/eunomia-bpf/ebpfos/commit/375525a9)'s [PX3 subprogram/NMI prototype](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/analysis.md)
retained two failed KVM runs:
`results/px3-private-stack-subprogram-nmi-20261010-01/` and
`results/px3-private-stack-subprogram-nmi-20261010-02/`. Both completed 256
native NMI pairs and admitted two 591-instruction BPF programs. The prototype
observer then returned EINVAL before compiled entry. Run 02's kernel log
reported two subprograms but no subprogram-array pointer.

`pahole` on the boot image's existing vmlinux and each probe's own module
identified the discrepancy: `bpf_prog_aux.func` is at byte 296 in the image
and byte 312 in the module. The observed `bpf_prog.aux` offset (80), auxiliary
function count (36), stack depth (28) and private-stack pointer (88) agree.
The module's source-level `aux->func` read therefore inspected another member,
producing the false missing-array observation. Its rejection was not a stock
verifier rejection or evidence that subprograms lacked private storage.

The booted existing image was Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
four-vCPU KVM, with the probe built using GCC 13.3.0/GNU ld 2.42.
The [run analysis and 64-row extract](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/analysis.md)
retain tool identities and both failed runs, rather than replacing them
with the final success.

## Root cause

The image/module type listings locate a specific incompatible field offset.
Inference: successful linking/loading and agreement on four other offsets
made a source-level member read appear credible without proving its layout.
The recorded `func_count=2`, `func_present=0` was the observer's interpretation
of wrong bytes, not the verifier's description of the loaded program.
[Type listings and final observer](https://github.com/eunomia-bpf/ebpfos/commit/375525a9).

## Options and trade-offs

Building a fully matching module/header cohort is preferable for general
kernel code, but requires additional preparation. Reading actual image debug
types keeps this small observer bounded and avoids copying canonical images
or BTF. It costs field-resolution work and cannot repair arbitrary mismatched
module code. Guessing the offset or suppressing EINVAL is cheap but supplies
no valid observation. The observer changes no compiled Linux behavior, stock
admission or product authority, and no performance comparison was measured.
[Design measurement and function/type safety](../../docs/design.md) require real
objects and faithful access; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence and
the unchanged verifier.

## Decision and rule location

The final prototype derives the observation offsets from the actual image's
debug types, read in place, and copies only those fields from referenced
program objects. The final KVM control then observes two private frames and
executes correctly. All three runs' saved type listings and neighboring
[CSV](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/measurements.csv)
retain the exact offset comparison. This changes prototype observation only;
it supplies no product access authority or stable internal kernel ABI.

The rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md): report
real identities and raw failures honestly. This prototype-specific repair
adds no general image signature or project loader ABI.

## Notice it early

Compare the specific fields an observer actually dereferences when a loaded
fixture reports impossible metadata. Preserve the boot-image and module type
listings, the stop before entry and the original error. Matching a version
string, module load or one early member does not establish the rest of the
layout. [Observed offset comparison](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/measurements.csv).

## Related lessons

[Private subprogram frames](private-stack-subprogram-nmi.md),
[mixed source headers](../../docs/dev/lessons/frozen-compiler-header-layout.md#partial-source-snapshot-mixed-headers),
[measurement identity](measurement-identity-drift.md).

## PP recurrence, October 16

The [private mapping policy run](../archive/experiments/pp-process-versions/analysis.md)
repeats the same #63-image/current-header trap: the module builds and loads,
but bpf_prog_aux.func_info moves from1120 to1136 and btf from1112 to1128.
The cold binder refuses before publication. Full pahole listings distinguish
this from the later genuine context refusal. Rebuilding the module against
the image's b809cfaaf37b headers restores the original offsets; the stock
verifier then correctly rejects a non-sleepable SYSCALL root. A normally
verified non-sleepable RAW_TRACEPOINT load context supplies the pure global
without attaching a tracepoint or changing verifier semantics. All failed
runs remain in that analysis's attempts extract. Matching the actual native
header cohort fixes the observation; suppressing the refusal would not.

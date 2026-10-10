# A loaded probe module read a kernel member at the wrong offset

A module can build and load against an existing image while current source
headers describe a different internal structure layout. Successful loading
and agreement on early members do not establish agreement on later members.

On 2026-10-10 the [PX3 subprogram/NMI prototype](../../experiments/proto/private-stack-subprogram-nmi/README.md)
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

The final prototype derives the observation offsets from the actual image's
debug types, read in place, and copies only those fields from referenced
program objects. The final KVM control then observes two private frames and
executes correctly. All three runs' saved type listings and neighboring
[CSV](../../experiments/proto/private-stack-subprogram-nmi/measurements.csv)
retain the exact offset comparison. This changes prototype observation only;
it supplies no product access authority or stable internal kernel ABI.

Building a fully matching module/header cohort is preferable for general
kernel code, but would require additional preparation here. Reading the real
image's types keeps this small observer bounded and avoids copying canonical
images or BTF. It cannot repair arbitrary mismatched module code. Compare the
specific fields an observer actually dereferences when a credible loaded
fixture reports impossible metadata; do not trust a version string alone.
[AGENTS.md](../../AGENTS.md) owns honest execution evidence and disk policy;
[design measurement](../design.md) owns the native/compiled comparison.

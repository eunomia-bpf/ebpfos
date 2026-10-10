# KOperation round 21: `func_info` layout diagnostic

The saved whole-LTO `xfrm_policy_lookup_inexact_addr` closure emits BPF ELF
with two `.text` functions and a synthetic `syscall` entry. The earlier
generic 8-byte alignment trial removed the padding between the two `.text`
functions but did not clear the stock verifier's `func_info BTF section
doesn't match subprog layout in BPF program` rejection.

For the aligned object, ELF symbols and `.BTF.ext` function records place
the `.text` functions at byte offsets 0 and 776. Libbpf joins their 97 and
62 instructions after the 7-instruction entry. A guest-only `syscall`
interceptor observed the actual `BPF_PROG_LOAD` call submit three function
records at instruction offsets **0, 7, 104**; the verifier log also prints
`func#0 @0`, `func#1 @7`, `func#2 @104` before rejecting the load. BTF
FUNC types are present for all three names. The offset observations do
not explain the verifier's later layout check, so no compiler rule is
justified by this trial.

In a real four-vCPU KVM boot, a diagnostic interceptor submitted the same
object with each combination of second and third `func_info` offset shifted
by -1, 0 or +1 instruction. All nine attempts reached the same layout
rejection; [offset-trial.tsv](offset-trial.tsv) records the matrix. This
interceptor modified only the guest's load request for diagnosis. It is
not part of the compiler or a proposed bytecode/metadata rewrite. A prior
metadata-removal diagnostic reached an invalid scalar access, but dropping
`.BTF.ext` would lose source function information and is not an active rule.
The image is the pinned round-16 `bzImage` (SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`),
guest Linux `7.1.8-00193-g72237ebe70b9-dirty`. Raw ELF parser,
interceptor, load requests and guest logs are under
`results/p-kop-20261001/func-info-trial/`; the original and alignment
objects are under `results/p-kop-20261001/{metadata-ir-trial,alignment-trial}/`.

This is cross-image synthetic-entry metadata diagnosis, not execution,
differential testing, or takeover. Arena compat isolation is not
verification. The fixed 139-candidate loop was not rerun; its round-16
baseline remains **35 codegen, 0 verifier, 0 takeover**. Next generic work
is the call ABI frontier and typed entry roots while the `func_info`
inconsistency remains open.

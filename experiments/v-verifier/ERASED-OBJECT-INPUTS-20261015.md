# Checked erased object inputs

| Rule / WK group | Size | Advanced | Admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Address-only erased inputs retain their native consumer's checked nominal type / native pointee | 47 | 38 | 38 | 0 | 4,096 matching observations |
| Map-to-object, scalar, fixed-memory and field-authority controls | 36 | 0 | 0 | 0 | — |

An ordinary `void*` forwarded exclusively to matching checked object consumers
now receives their BTF type before diagnostic input selection/read outlining.
Every actual caller must satisfy that type/lifetime requirement. NULL remains
allowed unless a source contract proves otherwise; existing NULL-use checks
remain. Reads, escapes, interior addresses, qualified pointers and scalar
buffers refuse this inference. No loaded pointer gains trust.

[Verdicts](ERASED-OBJECT-INPUTS-20261015.csv): all83 WK074803 class members
plus6 controls; eight-function PoC16 KVM loads, group132 loads /66 paired
originals.23 common native-ABI compilation refusals remain (4 pointee,
19 map-to-object); four baseline admissions remain. Source bodies compare
equal before checked-use lowering. Nominal nullable diagnostic inputs may use
NULL; global bodies are independently verified for all matching nullable inputs.
This proves own-body admission, not actual scheduler caller compatibility.

[Costs](ERASED-OBJECT-INPUTS-20261015-costs.csv): each advanced body retains
its existing1 NULL check /2–3 BPF slots (16–24B); the rule adds0 checks. Cycles
unmeasured. [Interface differential](ERASED-OBJECT-INPUTS-20261015-differential.csv):
a real current-task BTF pointer passes through compiled erased forwarding to
original native ptrace_may_access;4,096 results match a separate-guest direct
native-call oracle, across8 valid mode combinations. This is an interface test,
not scheduler execution through existing callers. [Controls](ERASED-OBJECT-INPUTS-20261015-controls.csv)
retain baseline/private-map verifier refusals and a different nominal symbol's
loader type refusal;76 host controls pass. Fixture adds0 NULL checks.

Raw `results/v-erased-object-inputs-20261015/`: paired plans/verdicts,
KVM serial/archives, differential logs and checks.tar.gz with frozen sources,
commands and hashes. Both arms use the same source authority/image; only
this type rule and generic diagnostic optional-input selection differ.
Borrowed ELF c46e44a960b1, boot88c947901ce9; Linux7.1.8#6, unchanged215e
checker/budgets. Earlier failed map ownership, applet and corrupt serial exports
are preserved without differential credit. Final chunk CRCs and gzip checksum
pass. WK full-run acceptance and common in-place scheduler execution remain
pending. No per-CPU or verifier change.

# Fixed-memory write authority

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Refuse typed-field erasure at fixed global memory calls; preserve memory-check access direction | 0 claimed; WK pending | Matching four-vCPU KVM: three unsafe admissions become rejections at four instructions; seven verdicts preserved. Load only; no native execution differential |

Independent byte-memory globals lose BTF field identity. Caller authority
cannot replace the callee's authority. The three reproduced writes target
typed scalar/pointer fields; none executes, including baseline admissions.
Stack writes, direct nullable NULL stores, callee-owned typed writes and
read-only field/pointer spans retain admission. Caller-only typed authority
and reads beyond the record retain rejection. Forwarding the requested access
direction repairs the shared checker; the changed verdicts exercise the new
global-call refusal before that checker.

Kernel `7939ca97abd7` changes two verifier sites, with unchanged budgets and
canonical configuration. The pair builds committed base `e81a26d9a` and that
patch, LLVM 18.1.3/pahole, two Make jobs/one LLD thread. No canonical asset is
copied and no image function batch runs. WK alone measures closure gain.

APIC's remaining scoped writers are `restore_override_callbacks` for
read/write and `__static_call_update` for the shared key field. Raw/map
coverage and unresolved key-object domains still block exclusion and closure.

[Verdicts/attempts CSV](fixed-memory-authority-20261012.csv),
[matching image identities](fixed-memory-image-20261012.csv). Raw:
`results/sc-fixed-memory-20261012/`, retained compressed as
`results/sc-fixed-memory-20261012.tar.gz`. It includes source snapshots,
identities, serial/verifier logs and failed attempts: C++ boolean typing,
interrupted BTF construction, kfunc primitive-type refusal before memory
checking, a corrected bounds expectation, an interrupted host build with
unknown cause, and a push using the parent's absent kernel `main` ref.
The corrected push uses the submodule's existing upstream ref before the
parent gitlink. The verified fixture-free image `9534c876d19e` is queued for
WK's normal refresh boundary, with its matching committed-source libbpf.
No additional full controller starts; the handoff CSV/receipt records the request.

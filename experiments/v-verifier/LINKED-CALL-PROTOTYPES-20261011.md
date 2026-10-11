# MC-named source prototypes, October 11

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain existing source declarations for MC-named inline assembly calls | Pending WK's next containing full run; scoped emissions 0→2: core `alt_reloc_selftest`, `arch_prctl_spec_ctrl_set` | 8,192 separate native/eBPF KVM pairs, zero six-word differences; two scalar helpers independently admitted. |

WK's linked C-register-ABI cluster contains 70 originals (plus one auxiliary
in frozen `175901`). Lazy MC inspection finds 163 sites in 69 originals and
two existing C prototypes. Most other names use custom get/put-user register
ABIs; source alternatives are discovery, not first-refusal attribution.
The extractor now preserves exact declarations after GlobalDCE. Local labels
and unknown names gain none; normal MC convention/effect checks still apply.

Matched scoped source snapshots clear both original compilation stops.
`alt_reloc_selftest` emits one exit instruction: its actual canonical callee
already returns void with `memory(none)`/`willreturn`. `arch_prctl_spec_ctrl_set`
emits 209 function slots and retains real `write_ibpb` and other imports;
their bodies and field proofs remain closure obligations. No original load
or whole-image batch ran here. Frozen WK `175901` predates this rule;
the four historical V repairs remain admitted in completed `145603`.

Five host extraction controls pass; three unrelated units remain identical.
The representative exercises extracted units, MC lifting and explicit scalar
calls with bounded private effects (8,000 distinct six-word tuples, 29 verifier
instructions, unchanged 1,000,000 limit). LLVM 18.1.3 BPFv3; separate canonical
native image `b068d04e…` and approved L1 `3fde97bea` image `2cb639d4…`, four
vCPUs/1 GiB each. Failed void-driver and missing-program-section attempts,
plus corrected feature-environment diagnostics, are retained. [Key CSV](LINKED-CALL-PROTOTYPES-20261011.csv).

Raw `results/v-linked-call-abi-screen-20261011/raw.tar.gz` retains snapshots,
scoped units/stages, failed attempts and complete KVM traces. Canonical
IR/BTF/images were used in place.
Archive SHA-256 `5ea569bf95fa15691e54f64482173152688b11cba03991290458cbfe83b0aebb`; 39987763 bytes, 1203 members.

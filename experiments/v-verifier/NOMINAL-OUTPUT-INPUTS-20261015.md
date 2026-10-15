# Nominal output inputs

| Rule / WK group | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Typed native output objects / map-to-object caller stops | 23 | 2 | 2 | 0 | Pending existing-caller framework |
| Native pointee / scalar / fixed-memory / field-authority controls | 60 | 0 | 0 | 0 | Not run |

Recovers the latest WK admission regressions `init_cfs_rq` and
`init_dl_rq_bw_ratio`. `writeonly` describes effects, not object identity:
the common diagnostic caller now supplies a real embedded native object to a
matching pointer-bearing nominal input. Scalar-only outputs retain buffers;
existing source allocations remain untouched. Original contracts, field and
lifetime checks remain. No per-function selection or new kernel mechanism.

[Function verdicts](NOMINAL-OUTPUT-INPUTS-20261015.csv) cover all83 class
members from WK `074803Z`, plus6 additional controls. Eight-function PoC:
16 real KVM loads; whole selected group:132 loads /66 paired originals.
Another23 share unchanged native-ABI compilation refusals before the driver
(19 in the caller group,4 in the pointee group). Four baseline admissions
remain. This is a scoped regression repair, not a full class-removal claim.
`dl_server_init` still lacks fixed-memory/write transport;
`init_entity_runnable_average` lacks source field authority;
`get_next_freq` still lacks a real typed producer. Next: repair producer and
argument transport at those remaining interfaces; do not erase their checks.

Four generic host controls pass; all66 loaded original bodies compare equal
and have byte-identical BPF instructions. [Per-function costs](NOMINAL-OUTPUT-INPUTS-20261015-costs.csv):
repaired bodies add0 NULL checks or instructions (8 and40 BPF slots).
Each diagnostic caller adds1 NULL check, costing4 BPF slots (32B), and grows
5→12 slots including typed-object setup. Unguarded cost variants are host-only,
never loaded. Cycles, execution and representative differential remain
unmeasured; WK's next batch and the common in-place framework are pending.

Raw: `results/v-nominal-writer-inputs-20261015/`, `checks.tar.gz`, final
`verdicts-2.json.gz`, `plan-2.json.gz`, `kvm/2.{serial,tar}.gz`; PoC is guest1.
Canonical named units were extracted without copying the image/whole IR.
Both arms use identical `04233cdde` type lowering, source authority and all
other stages; only the generic load driver changes. Actual borrowed U image
ELF `5cf80e58dcda`, boot `7a2513ccf1be`; unchanged `215e` checker and budgets.
Frozen tools, complete sources, commands and hashes are archived. No entry is
attached or executed, no verifier relaxation, no per-CPU lowering change.

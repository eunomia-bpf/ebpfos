# Preserve nominal writer arguments

| Rule / group | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Checked nominal kernel-record writers; scheduler fixed-memory authority stops | 31 | 2 | 1 | 0 | Pending common in-place framework |
| Same rule; prior scheduler regressions | 6 | 1 | 0 | 0 | Pending |
| Unchanged controls | 2 | 0 | 0 | 0 | No execution |

`account_user_time` newly admits; `account_system_index_time` reaches its later per-CPU bounds rejection. The separate regression `set_task_max_allowed_capacity` reaches a scalar-field rejection. Five other regressions remain behind internal-callee binding failures, including the lost admission `account_system_time`; none is reported recovered. No baseline admission is present in this particular scope, so lost0 is not a whole-image regression proof.

The compiler recognizes original pointer-bearing kernel-record writers with matching source/native layouts and closed field uses, retains their nominal BTF argument, and requires a checked trusted producer at each call. Optional source uses keep nullable contracts. Existing argument annotations survive writer/reader byte-ABI description and callback preparation. Scalar-only records, byte buffers, unknown layouts, atomic stores, unresolved use graphs and original qualifiers keep their existing handling. These are caller obligations, not inferred trust, field ownership, stored-value type or lifetime. No verifier/kernel/KOperation or runtime adapter changes.

Ten representative source units precede the complete39-function host check. All31 WK fixed-memory stops reproduce in the paired baseline. One corrected scoped KVM guest checks78 paired objects, same15098517 image, authority, four CPUs/4096 MiB and unchanged limits. Real inside-module unresolved symbols remain visible rather than becoming native substitutes; those checks do not establish module closure. Twenty-seven trace address-forwarding cases and two other class members remain; next is generic address-value transport, followed by typed publication/container use graphs. WK's next module/full measurement and representative in-place differential remain pending. No compiled entry executes here.

| Advanced original | Existing NULL checks before → after | Candidate guard cost | Total body slots before → after |
|---|---:|---:|---:|
| `account_user_time` | 0 → 0 | 0 | 16 → 16 |
| `account_system_index_time` | 0 → 0 | 0 | 13 → 13 |
| `set_task_max_allowed_capacity` | 2 → 4 | 12 slots /96 bytes | 51 → 45 |

The last two added guards protect newly typed, unproved field pointers; they do not prove the remaining scalar access. [Every program](TYPED-WRITER-CONTRACTS-20261015.csv) and [per-function checks/cost](TYPED-WRITER-CONTRACTS-20261015-costs.csv) include support and driver instances. Static guard cost compares the same candidate with its NULL pass omitted for host code-size measurement only. No unguarded program is loaded. Runtime cycles are unmeasured. Twenty-seven generic host controls pass, including layout/flavour refusals, nullable/mandatory writers, scalar-buffer exclusion and preservation of existing roles through packet lowering.

Raw: `results/v-typed-writer-contracts-20261015/`, `kvm/2.serial.gz`, `kvm/2.tar.gz`, `source-driven-kvm-verdicts.json.gz`, `function-costs.json.gz`, frozen `checks.tar.gz`. Compiler pair usesc0d8e15e0 plus only the two owned implementation changes; other stages reproduce WK43aef470 and borrow matching tools. The first78-load diagnostic (`kvm/1.*`) creates the driver after lowering and masks two entry stops; it supplies no acceptance delta. Selected extracted inputs are recovered before WK retires its scratch tree; canonical IR/BTF/images are read in place. Final lowered `units/*.bc` are not early inference inputs.

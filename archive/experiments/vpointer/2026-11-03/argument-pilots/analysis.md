# Incoming-pointer candidates withheld after zero admission gain

Two generic source-contract prototypes were evaluated against retained roots from
the original 3,471-function pointer_provenance cohort. Neither is production code.
Both preserve executable operations and use the same frozen Native49-compatible
kernel, root inputs, census packager, codegen and original-verdict KVM exporter.
Every selected root is loaded in both arms; diagnostic retries do not own tiers.

| Candidate | Roots | Verified before | Verified after | Native before/after |
| --- | ---: | ---: | ---: | ---: |
| Address-word source pointer view | 15 | 0 | 0 | 0 / 0 |
| Late inferred read non-null requirement | 47 | 16 | 16 | 0 / 0 |

The first candidate recovers only an integer formal used exclusively as a pointer
cast, with a complete whole-value source debug binding, matching native record,
no NULL observation, and a bounded source read dominating every returning path.
Explicit source/native argument contracts remain exclusions. In
`bpf_for_each_map_elem`, the checked source precondition changes incoming R1 from
scalar to trusted bpf_map. Its next instruction still fails: the loaded map->ops
is an untrusted nullable bpf_map_ops pointer. A first-rejection register change
is not a verified function.

The second candidate strengthens only the compiler-owned nominal read profile,
retaining its untrusted permission and requiring a mandatory bounded source
access. The focused source change in `srcu_batches_completed` does not change its
verifier state: the incoming srcu_struct was already non-null. The later loaded
srcu_usage pointer remains nullable and rejects its dereference. The individual
CSVs retain actual successor diagnostics, including unchanged failures.

Following the maintainer's two-zero-gain rule, both prototypes are withheld and
work returns to retained-global provenance, which supplied the largest verified
gain in the preceding whole-class replay. An additional catalogue check found
zero class roots referencing the unsupported irq_trigger array fragments, so no
array-projection change is made. The daily full-class baseline remains 128
verified from the completed scalar-fragment replay. These pilots neither update
whole-image M2 nor claim a new full-class admission count. Native-call contracts,
typed-store rules and other workstreams' classes are unchanged.

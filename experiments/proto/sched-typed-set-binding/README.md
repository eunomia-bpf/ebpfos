# Linked scheduler object with real Linux storage

Question: does U's typed-global path clear the complete scheduler object's
private-map arguments, and what stops the next set-wide publication?

Setup: retain all 135 members of WK's `093420Z/sched` cohort from the preceding
[set-binding prototype](../sched-set-binding/README.md). Apply the normal C++
`ebpfos-native-kernel-globals` pass with U's typed image, rebuild the generated
callers, link one object, and load it in KVM. Linux bodies retain their ordinary
checked interfaces. The generated reachability entry is never executed.

Result: **the private-map refusal clears; the full object still rejects**.
All 135 units enable typed storage, with 62 bindings across units and 36 final
`.ksyms` declarations. Both `calc_global_load_tick` and `update_rq_avg_idle`
receive the current CPU's actual `runqueues` object through helper154,
`bpf_this_cpu_ptr`. No mutable source global remains a private allocation.

The same 3,476-slot BPF object receives three normal KVM checks:

| Writer metadata | First failure | Processed instructions |
|---|---|---:|
| Rediscovered after linking | `__init_swait_queue_head`: existing source writes lost | 1,082 |
| Retain existing source rows, translate exact BTF graphs | `calc_global_load_tick`: typedef identity lost | 2,002 |
| Retain native VAR typedef in writer rows | `set_sched_topology`: stored pointer is untrusted or expired | 13,243 |

The final refused prefix completes 127 independent global checks, including
113 selected Linux functions and 14 support functions. **Zero full-object
admissions, published members or timed calls.** A checked prefix is not an
admitted component. All runs retain the normal 1,000,000-instruction limit.

What it teaches: bind source allocations and build callers against the same
storage-aware image; retain source writer metadata across physical ABI
lowering, including the native VAR's typedef identity. This fixes destination
identity and permissions. It supplies no lifetime for a pointer stored there.
The next obligation is the actual `set_sched_topology` input and its producer.

[Analysis](analysis.md), [RT/U/V handoff](handoff.md),
[verdicts](admission.csv), [members](members.csv), [counts](counts.csv).
Raw: `results/proto-sched-typed-set-binding-20261015-01/`.
No product/kernel change, new operation, whole-image batch or verifier change.

Reproduce with `run.py --out results/<unique-run> --stage build`, then
`--stage authority` and `--stage load`. If consuming the concurrent nominal
writer repair, use `--stage fields-refresh`, then regenerate `authority` and
load again. `finalize` resumes code generation after a completed caller build.
The borrowed retained sources, RT loader/headers, typed image and exact compiler
snapshots are identified in the analysis. `report.py --out results/<run>`
extracts this run's three named attempts without rerunning KVM.

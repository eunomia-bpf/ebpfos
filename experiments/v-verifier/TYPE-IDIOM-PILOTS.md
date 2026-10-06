# Type idiom designs and first pilots, 2026-10-06

The [second pilot step](LIST-PREDICATE-PILOTS.md) subsequently proves two
native-list predicates in place and exercises the bitfield reader. Counts
below are the retained first-step results.

Design step `4d4a6c11` writes the six [type idiom designs](../../docs/idioms/README.md).
Broad error-message retries are stopped. An unverified scalar-union draft was
reverted, its two untracked fixtures removed, and the old owned 6531 build
retired. No product compiler, kernel source or verifier change is landed in
this step. Existing C++/LLVM lowering supplies the first proven subset.

## Per-idiom result

| Idiom | Design written | Real current-cohort pilots | Built | Stock admitted | Running | Result |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Per-CPU | Yes | `irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle` | 2 | 2 | 2 | Named current-CPU reads pass |
| Lists/container-of | Yes | `pid_delete_dentry`, `insert_vmap_area`, `reusable_anon_vma` | 3 | 1 | 0 | Unproven; list predicate admitted only |
| RCU pointers | Yes | `__get_file_rcu`, `__legitimize_mnt` | 2 | 0 | 0 | Unproven; pointer/reference and scope contracts remain |
| User copies | Yes | `memdup_user`, `strndup_user` | 0 | 0 | 0 | Unproven; nonstruct pointer-result entry contract missing |
| Tagged pointers | Yes | `next_uptodate_folio`, `shmem_get_folio_gfp` | 1 | 0 | 0 | Unproven; pointer bitwise operation / missing native BTF FUNC |
| Unions/bitfields | Yes | `free_vmap_area_rb_augment_cb_rotate`, `free_tail_page_prepare`, `tracefs_d_revalidate` | 3 | 1 | 0 | Unproven; bitfield reader admitted but unbound |

All **14 names** occur in the matching **1,012-function / 2d3e88d9f**
canonical cohort. The diagnostic build emits **11** complete functions and
loads every emitted object in real four-vCPU KVM, with **4 admissions**.
First rejection classes (a)/(b)/(c) are **5/1/1**; three functions stop before
codegen. The [complete pilot table](type-idiom-pilots-2d3e88d-20261006.tsv)
retains every stage and raw first diagnostic. These are small pilots, not a
whole-cohort rerun or an admission gain over a matching control.

The two worker callbacks initially inspected use a scalarized `void *`, not
the claimed tagged-work encoding. Source inspection and M2's idiom sets
exclude them from the final tagged pilots; their extra diagnostic objects
and outcomes remain in the raw evidence. The replacement XArray functions
have actual pointer/value/internal-entry predicates. No function body is
handwritten or rewritten to simplify a pilot.

## Per-CPU execution evidence

The C++ MC lifter imports native per-CPU globals as `.ksyms` and emits
`bpf_this_cpu_ptr` (helper 154). The verifier requires genuine per-CPU VAR
provenance for its input. The helper selects the current CPU instance and
returns readonly storage; no readonly cast creates a per-CPU flag. The final
objects contain **3 helper-154 calls** for `irq_fpu_usable` and **2** for
`rcu_is_cpu_rrupt_from_idle`. Layout recovery is not write authority or a
lifetime/reference contract.

The canonical measurement image admits both objects, but composition fails
before loading or binding a provider because `/dev/ebpfos-cohort` is absent.
That actual failed guest and pending-result report are retained. Native
control equality from this failed attempt is not counted as execution.

An isolated runtime image is then built from committed kernel **2d3e88d9f**,
using frozen C++ **3206638dcbc0d9df33a1fd5560e020b30b8b494e** to instrument
native entries and the existing generic cohort owner for **just these two
functions**. The kernel C sources remain the committed snapshot. Existing
Python orchestration invokes C++ passes and Kbuild; it emits no source/IR/ELF
repairs. This does not modify M2's source, build output or active image.

The two functions are freshly cut and compiled against this image's actual
BTF, symbols and KOperation IDs. Separate stock-load and composition guests
both reach `F_GUEST_END`, QEMU exit zero and empty console recovery. Both
objects pass, publish and bind; real native calls execute their compiled
bodies in the same BusyBox workload:

| Function | Stock admitted | Compiled calls | Fallbacks |
| --- | ---: | ---: | ---: |
| `irq_fpu_usable` | 1 | 1 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 1 | 48 | 0 |

**2 admitted / 2 running / 49 compiled calls / zero fallbacks**, native-equal
stdout, workload exit zero and first divergence **−1**. This is a bounded
current-CPU read demonstration, not a proof of all per-CPU operations or all
input states. Explicit-CPU selection, writes, atomics, migration between
steps and reference/RCU transfer are outside the proven subset.
`rcu_is_cpu_rrupt_from_idle` reads CPU counters; it is not an RCU-pointer
lifetime pilot despite its name. The other admitted diagnostic examples
are not bound by the isolated two-function image and count as zero running.

LLVM **18.1.3**, stock Linux **7.1.8**, source IR/cohort from
`/workspaces/canonical/20261006-2d3e88d9f/`. Pilot runtime image SHA-256:
`6ce62772ff33e950b77091bef7cd7d938a64dc87ef1288722312564d16aa96a7`.
Every guest uses **four vCPUs / 3 GiB**, with no global lock, queue or resource
cap. Only the owned Kbuild output lock protects its files during construction.

Read-only form audits pass for the **11 diagnostic objects / 27 functions /
11 published exits / one KOperation sidecar**, and separately for the
**2 runtime objects / 6 functions / 2 published exits**. No indirect call,
reserved-register operand or invalid terminal is emitted. The previous
30 invalid-form fixes remain at their IR origins; this step does not change
them. The upstream classifier is unchanged (SHA-256
`e4a20c62e2a46eae253379992da8371ee0a6ea9871f83bdf065b71d5973194ac`).

## Census priority and remaining obligations

The completed M2 current-source census (`de8da77e`) is retained as a small summary,
greedy coverage table and the fourteen pilot idiom sets. Its outcome labels
project prior e8e/5bc names onto the new pin: **1,008 joined / four unmeasured**,
not new-pin admissions. Its detectors can miss erased types and identify
candidates rather than prove protection, ownership or loop bounds.

Type investigation order follows measured prevalence: per-CPU **460 current
roots / 344 projected load rejections**; list/tree **260/210**, container
candidates **122/94**; RCU **97/74** and protected-load candidates **51/36**;
tagged-pointer candidates **59/40**; user-copy APIs **34/12**. These sets overlap.
Unions/bitfields are not separately counted, so their payoff is unranked.

The greedy model first covers **108** rejected roots only after per-CPU,
writable fields and mutating native effects are all handled. Its next
list/loop/lock/indirect bundle covers another **260**, and container views add
**43** after those bundles. This measures observed candidate-set coverage,
not predicted admissions. The readonly per-CPU pilot does not implement the
mutating effects in that first bundle.

The other five designs have not passed complete-function pilots. Container
recovery still lacks some early source enclosing evidence; trees also need
write authority and iteration/scope handling. RCU needs genuine lifetime and
reference transfer. User copies need bounded owned destinations, compatible
fault semantics and an appropriate entry/result contract. Tagged values need
a source encoding/discriminator proof rather than pointer arithmetic erased
into scalar bits. Union/bitfield storage needs an alternative-specific
pointer contract, preserved storage width and field/effect authority. Their
raw failures remain reported; no broad rollout or new whole-cohort running
gain is claimed. Arena compat provides isolation, not verification; none of
these successes is an arena-compat claim.

## Raw evidence and retention

`results/v-type-idiom-pilots-2d3e88d-20261006.tar.gz` retains source cut inputs,
all diagnostic and runtime objects, effective recipes, frozen C++ artifacts
and sources, native image/ELF/config/map, Kbuild commands/logs, native metadata,
helper/form audits, all five guest transcripts (including the failed
composition), and complete per-idiom outcomes. The retained image/ELF and
small source cuts are explicitly cited here; the large whole-kernel IR stays
on the canonical PVC. The old completed 6531 results remain compressed.

The abandoned pre-phase draft diagnostics are separately archived in
`results/v-aborted-union-scalar-design-switch-20261006.tar.gz`; no cohort
rebuild or guest from that draft is claimed. No removed Python generator is
restored or called. Completed owned transient cuts/guest files are reclaimed
and one owned kernel build variant is kept for reuse.

Archive: **1,053 files / 58,748,765 bytes**, SHA-256
`30724f55d15e83d00b208ee37494f7572699b1cd52e7ed7e816a93bee8891afc`.
All **1,052 payload hashes** verify after readback; `gzip -t` passes.
Expanded results and completed diagnostic/guest cuts are removed. The one
owned active kernel variant is retained for reuse.

**End counts: per-CPU pilot 2 accepted / 2 running, classes 0/0/0;
14-function diagnostic selection 4 accepted, classes 5/1/1.**

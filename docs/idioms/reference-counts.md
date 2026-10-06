# Reference counts: verifier-native design

Status: design draft; no pilot admission or execution claimed. Ranking awaits
M2's idiom census. Pointer-result denial counts do not distinguish counted
references from borrowed pointers.

## Representation

An ordinary get operation returns the exact BTF object type with
`KF_ACQUIRE`; an increment-unless-zero operation also has `KF_RET_NULL`.
A put consumes that acquired reference with `KF_RELEASE` and invokes the
native put/destructor path. Each acquired reference has its own verifier
identity even when two gets refer to the same underlying kernel object.

The original refcount may have saturation, resurrection rules, memory
barriers and a last-put destructor. Plain BPF arithmetic or an atomic add
alone does not implement that contract. Preserve the kernel primitive's
semantics. BPF `bpf_refcount_acquire` applies to its supported BPF object
layout, not arbitrary native `refcount_t` or Linux `file_ref_t` fields.

A non-owning RCU lookup remains RCU-typed until a real get succeeds. Acquiring
from that pointer must use the upstream RCU contract and the correct native
increment primitive. Null or a failed increment creates no ownership.

## L1 versus compiler

L1 exposes generic effect operations with exact BTF types, acquisition/null
flags, optional `KF_RCU` and matching consuming put operations. A compiler
emits any required typed adapters from BTF and proven contracts; the kernel
provides the actual native lifetime operation. It does not interpret IR or
infer ownership from function names.

The C++ pass recognizes the native counter/get/put protocol from IR and its
contract, preserves success/failure control flow and threads the acquired
SSA value to uses, puts and ownership transfers. BTF records types and some
annotations; an unannotated pointer result does not establish whether a get
occurred. It must never be blanket-registered as acquired.

Pairs spread over source functions must be linked into one component, with
local subprograms/inlining where upstream ownership state cannot cross an
independently verified global boundary. A native entry accepting an owned
reference and a native return delivering one need explicit caller/callee
ownership handoff, beyond ordinary trusted argument/return type checking.

## Soundness obligations

1. Each success performs precisely the source get and creates one verifier
   reference; failed increment-unless-zero returns null with no reference.
2. Each consuming put performs the source decrement and its actual last-put
   destruction. The verifier invalidates aliases to that acquired reference.
3. Additional successful gets represent additional native references; release
   of one does not invalidate the other object's independently held lifetime.
4. A borrowed field/RCU load never manufactures an acquired reference. Do not
   add a fake acquire that merely casts a pointer to satisfy the checker.
5. Returning or publishing a reference transfers the existing native count;
   it does not silently increment again or compensate with an extra put.
6. Native barriers, saturation and destructor effects remain intact, including
   sleeping or deferred cleanup. Sleepable operations need sleepable entries.

Verifier ownership is an obligation count, not an assertion that the native
numeric counter equals one. Source-only uniqueness tests such as
`page_count(page) == 1` require their original synchronization and cannot be
inferred from the existence of one BPF reference.

## Pilot plan and present limits

Candidates: `__get_file_rcu`, `get_task_exe_file`, `put_pid`. They cover a
race-rechecked file get, RCU lookup with acquired result, and a last-put path.
Their counter and destructor callees remain linked or typed native effects;
no pilot may replace the entire candidate body with one native import and
count that as compiled execution.

| Design written | Candidate functions | Admitted with this design | Running with this design |
|---|---|---:|---:|
| yes, draft | three above | 0, untested | 0, untested |

`put_pid` accepts an existing owned reference, so its present ordinary trusted
entry pointer is insufficient for `KF_RELEASE`. The caller must transfer that
reference through a verified entry contract or be linked into the pilot.
`__get_file_rcu` retries after a changed slot, releasing each rejected
candidate; both its RCU and loop idioms must be implemented. Returning the
owned file pointer from `get_task_exe_file` requires a real native ownership
handoff; a scalar return masquerading as a pointer is not admissible.

Pilot proof includes rejected double put, missing put and use after put,
failed-get cleanup and a concurrent RCU-slot change; then real four-vCPU KVM
substitution with identical output and actual function invocation counts.
Concurrent stress complements verification; it is not a proof of all races.

## Pinned implementation evidence

Native examples: `kernel/fs/file.c:__get_file_rcu`,
`kernel/kernel/fork.c:get_task_exe_file`, `kernel/kernel/pid.c:put_pid`.
Upstream typed acquire/release: `kernel/kernel/bpf/helpers.c:bpf_task_acquire`
and `bpf_task_release`; flags and lifetime state are in `include/linux/btf.h`
and `kernel/bpf/verifier.c`, at the chosen pilot's matching image pin.

M2's refined census labels 113 functions with reference-count candidates.
The initial aggregate-layout detector labelled 240; its false
`rw_verify_area` counter candidate has been removed. These are observed
idioms, not admission forecasts. Kernel-field writes and native effects are
separate dependencies, so reference counts alone do not establish a pilot.

Investigate references after locking: M2's conditional sequence adds 31
candidate-covered functions when reference counts join the preceding bundle.
That depends on all preceding designs and does not predict 31 admissions.
Select actual get/put regions; merely reading a structure that contains a
counter does not exercise this design.

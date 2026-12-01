# Typed real globals: complete measured storage group

**181 functions; advanced 37, admitted 0, lost 0.** All 177 compilable pairs
receive KVM loads (354 total); four functions retain the same assembly
refusal in both arms. The three admitted controls, `name_to_int`,
`pcpu_next_fit_region` and `pcpu_next_md_free_region`, remain admitted.
No original body is attached or executed, and there is no runtime-cost claim.

This applies the [eight-function PoC](../typed-kernel-globals-20261015/analysis.md)
unchanged to the complete union of three classes in WK's completed
003254 measurement: 98 map-value arguments, 43 scalar accesses and 40 native
pointee restrictions. The older roughly290 and117 counts are different
measurements. The scheduler module is now the maintainer target; this completed
BusyBox-class result is published before moving to that cut.

## Removed instances and remaining causes

The generic C++ rule makes **423 typed native bindings in 81 functions**,
including 88 scalar/pointer/array/union storage views. It removes **108 emitted
private Linux-variable instances** (114 →6) and three private boot-capture
cells (5 →2). Six compiler string constants remain separate: they are not
Linux named-variable bindings. All source bindings and refusals are retained
in [storage.csv](storage.csv); [private-objects.csv](private-objects.csv)
separates actual variables, captures and compiler constants.

Fifteen visible type-class stops disappear: **nine scalar-only native pointee
stops and six scalar-access stops**. They reach NULL, pointer lifetime,
variable-offset or typed-store checks instead. Twenty-two additional roots
pass private-initializer symbol binding and reach verification. These counts
are disjoint; the latter are binding progress, not fifteen more repaired type
failures. Fifteen type-class failures are newly exposed behind those binding
stops, so the total visible type-class count stays **118 →118**. A net count
alone would hide both progress and remaining work.

Eight candidates now stop on nullable native arguments, two on pointer
ownership, and three on pointer-store obligations. Many remaining map-value
errors are synthetic entry arguments, including `__do_wait`'s wait_opts:
its actual tasklist_lock is now a typed kernel symbol. V keeps pointer loads,
NULL/lifetime proofs and argument producers. No field permission, pointer
trust or non-null fact is invented by this storage rule.

Six actual variable copies remain: `invalid_mnt_idmap` and `nop_mnt_idmap`
in three functions, all refused for physical layout mismatch. Two instruction
capture cells retain explicit refusals (`runtime_shift_d_hash_shift` and
`runtime_ptr_USER_PTR_MAX`). They are not silently rebound to guessed kernel
variables. This diagnostic has **not** made every source allocation suitable
for publication. Unresolved live Linux allocations must block the eventual
shared in-place publication path; a private copy is not an execution fallback.
The compiler tool is still opt-in, not the default WK pipeline.

`pcpu_next_md_free_region` admits in both arms of this actual run.
`pcpu_chunk_refresh_hint` stops before its body in both arms: this image lacks
the native `pcpu_block_update` binding. That is the latest stop measured here;
the older pointee35 result belongs to a different context.

The four common compilation failures are `__d_lookup` (uncaptured runtime
shift) and `__x64_sys_rt_sigaction`, `do_pipe2`, `proc_pid_readlink` (existing
exception-recovery assembly). None is a candidate-only compilation loss.
[functions.csv](functions.csv) records every member, source phase, paired
object/authority hashes, checked-root status and exact first diagnostic.
[causes.csv](causes.csv) retains the full before/after counts.

## What was checked

One real four-vCPU/4-GiB KVM guest loads the complete group with the same
native-data BTF relink as the PoC, SHA-256
`e8dde35bd37531ceb3bdac8860baf033e5b52e5cba81b5d11afc2bb65068afe0`.
It reports Linux7.1.8 #6, Oct12 21:05:48; its retained native machine code and
checker source are P's215e4ffe8, not the newer kernel checkout. The PoC's
21,854 full native FUNC graph comparisons still apply to this identical image.
LLVM18.1.3/BPFv3 and the frozen WK035022 tools are shared by both arms.
The guest transport deadline is30 minutes; the ordinary verifier retains its
1,000,000-instruction limit and all existing safety checks. All logs are
complete. No new KOperation, registration, checker analysis or verifier budget.

Both arms retain the actual registered native callees and exclude the root
from the native boundary. This is an own-body diagnostic, not closure or
existing-caller execution. 144 selected inputs preserve WK's prepared source
proofs. For37 inputs containing numeric KOperation calls, original canonical
bodies are lowered afresh against this image instead. Selection is structural
and recorded for every member, not a per-function compiler exception.
`source-selection.tsv.gz` and canonical/prepared extraction archives preserve
that choice. No emitted bytecode is patched. It is a new controlled pair,
not a claimed delta in WK's different compiler/image context.

The mechanism remains the one PoC rule: actual persistent allocation,
unique VAR/ELF identity, complete source/physical layout agreement, ordinary
typed `.ksyms` access, and existing typed-store checking. Boot captures can
reference immutable original variables in this post-boot diagnostic; this
does not prove a before-init execution contract. Host layout, capture,
initializer and existing identity controls are the preceding PoC's unchanged
checks; they are not rerun or counted as new KVM execution here.

Raw: `results/u-kernel-globals-class-20261015/`, especially
`storage-class181-serial.log.gz`, all354 `scope-*.json.gz`/
`scope-*.verifier.gz`, input archives, final products, source selection and
all compiler command receipts. [counts.csv](counts.csv) and
[identities.csv](identities.csv) are the small committed extracts; all six
CSVs together are below180KB. The owned build peaks below0.5GB, below the2GB
limit. It is archived/hash-checked and retired after this result is pushed;
raw intermediates may be reduced only after the analysis/extract are pushed.

## Next scope

Apply the same storage mechanism first to the **827-function kernel/sched
module cut**, using original per-CPU runqueues and the existing checked native
boundary only outside that module. Coordinate with V's pointer rule through
committed compiler code. Every admitted entry must ultimately run in place
through the common framework and existing kernel callers; this load-only
result supplies no such execution credit. No per-function runtime wrapper or
replacement is introduced here.

For loops, try proven bounds and register-resident state first. Splitting or
iteration budgets are only for cases without a provable bound; measure their
per-call cost. PX2's may_goto observation is a prototype handoff, not evidence
that an arbitrary scheduler loop or error path is equivalent or inexpensive.

After `745ec0136` was pushed, all893 archived selected inputs, ELF objects,
authority tables and key tools/image members matched their live hashes. The
owned build was deleted; checked compiler intermediates were reduced while
keeping inputs, final products and every command/KVM receipt.
[Retirement](retirement.csv) records the removed bytes. Only shared tools and
the exact new scheduler image inputs were carried into the next owned build.

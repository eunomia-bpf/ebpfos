# Linked scheduler component, 2026-10-15

**Functions active together: 0.** All 135 retained WK scheduler entries now
link into one BPF object. The final whole-object load is refused; 113 original
bodies and 14 compiler support bodies pass their independent checks before
the first failing body. A checked prefix is neither admission nor execution.
No compiled BusyBox differential or per-call timing is claimed.

Raw commands, failures, guest serial output, verifier logs, native control
output and retained build inputs are under
`results/rt-scheduler-component-20261015-01/`. The small committed extracts are
[counts](../../archive/experiments/rt-live/component-data/counts.csv), [every original function](../../archive/experiments/rt-live/component-data/functions.csv)
and [whole-object attempts](../../archive/experiments/rt-live/component-data/attempts.csv). Regenerate them with
`component_extract.py --raw results/rt-scheduler-component-20261015-01 --out
archive/experiments/rt-live/component-data --final kvm-10`.

## One complete source set

The input is WK's retained 135-function `093420Z/sched` cohort, compiler
`024730ba1`, not a union with the later scheduler refresh. Every original
unit matches its retained source SHA. Normal
`ebpfos-native-kernel-globals,globaldce,verify` lowering binds original Linux
globals before `llvm-link-18` links the entire set. This removes duplicate
private allocations such as `__num_online_cpus` and `jiffies_64`; lowering
keeps references to actual native storage. It introduces no new KOperation.

The linked library contains 135 originals plus 17 existing support bodies:
38 internal direct calls, 24 native direct calls, 79 existing instruction
descriptor calls, 12 helper calls, and zero unresolved call sites in this IR.
That is a call-shape audit, not proof of full semantic closure or admission.
No Linux function receives an activation adapter. The existing diagnostic
input builder creates one load-only reachability root, inlining only its
generated callers. The 152 Linux/support bodies remain separate global
subprograms, retaining their independent checked interfaces. The root is
never executed. The resulting object has 3,476 BPF instruction slots.

Two preparation defects were measured and repaired generically. Running the
old builder repeatedly reset previous program sections; normalization now
happens once. Multiple independent program roots then correctly failed map
exclusive ownership (`EBUSY` in `kvm-04`). One component now owns its
diagnostic input maps through one root. A shared, already-used `.ksyms`
declaration was previously skipped by later generated callers, causing them
to supply private maps where `calc_global_load_tick` and
`update_rq_avg_idle` require typed Linux objects (`kvm-05`). Reuse now requires
the existing declaration's complete matching layout/debug description and
extent, with no initializer, TLS or address-space change. Live declarations
are never retyped. These are load-only inputs, not evidence that native
entry callers satisfy every compiled interface.

## U's storage path and the remaining failure

U's typed storage representation from `02e3cac51` is enabled. U's
`243a38327` exporter, including the shared per-CPU expression recognizer
used by the `55500676d` results, supplies source write destinations through
real global and CPU storage. The exporter is built from a committed
`c80835910` source/header snapshot, with the small nominal-ID fix below;
other workstreams' uncommitted headers are excluded. The storage lowering plugin
is frozen with the original `024730ba1` source cohort. This round does not
recompile new Linux originals or replace source code with test bodies.

There were two distinct metadata losses after linking:

* A native optimized prototype can remove unused parameters. Rediscovery
  alone lost the existing source write set for `__init_swait_queue_head`
  (three source parameters, one physical native parameter). The pipeline
  now retains the selected original compiler's 58 source-owned records and
  joins freshly discovered records before load. It infers no authority from
  execution or another function's write set. `kvm-06` and `kvm-07` retain the
  before/after failure.
* The older exporter lacked real scalar/global storage destinations.
  U's exporter clears `__sched_clock_gtod_offset`'s real global write:
  `kvm-08` reaches 67 originals and three support bodies, then stops at an
  atomic global update.
  The exporter used stripped struct ID 228 for `calc_load_tasks`, whereas
  its native VAR and loaded pointer retain typedef ID 32404
  (`atomic_long_t`). The compiler now retains that exact VAR type for
  pre-load write authority while using its stripped type for layout checks.
  It grants no equal-layout alias, pointer-value or lifetime fact. Scalar,
  pointer-writer and nullability inference output remains unchanged.

U handoff: the missing integration path was the nominal declared type of a
typed global whose storage is already a struct; this commit repairs it in
the common field exporter. No verifier change or budget increase is used.
The final metadata is rebuilt from the selected original authority plus
the current exporter, rather than unioning earlier diagnostic tables.

`kvm-09` and the final clean `preparation-08` / `kvm-10` reach the same new
failure: `set_sched_topology`, at the store of its argument into the real
`sched_domain_topology` pointer cell, rejects with **stored value is
untrusted or expired**. This is a pointer-value/lifetime contract failure,
not a private-map destination or missing scalar write declaration. The
argument is modeled as `untrusted_ptr_sched_domain_topology_level`; its
type/address alone cannot authorize publication. The next repair belongs
in generic checked input/value contracts, preserving the stored-value
check. The whole set stays unloaded and no subset is activated.

## Matching execution image without descriptor rewriting

Retained source instructions carry image-local numeric descriptor IDs.
The previous RT image is not interchangeable: the read-only library audit
finds 79 mismatches there. Reusing that image gave the initial `EINVAL`
in `kvm-01`; that attempt also exposed the lost-root section defect and
receives no complete-set credit.

The native image is relinked from WK's unchanged original aggregate machine
object, borrowing it in place. U's existing zero-offset storage views are
appended to its already-finalized BTF. The normal Linux final link,
kallsyms and boot compression remain. A host `resolve_btfids
--preserve-ids` mode skips re-sorting an already-finalized BTF while still
resolving and patching symbols. It rejects simultaneous native/type-mutating
modes. The host-tool change is kernel submodule `82f7f089e`, pushed before
the parent gitlink. There is no kernel verifier or native machine-body
change in that commit.

The image audit preserves all 67,087 original type records at their IDs,
including 21,878 FUNC records; 3,630 VARs gain the existing storage view and
1,311 types are appended. The matching library audit has zero descriptor
binding failures. The first image attempts retain the already-final per-CPU
layout refusal, the sorted-BTF ID drift, and an incorrect resolver wrapper
argument. The corrected image boots in the owned KVM guests without kernel
faults. Numeric descriptors or bytecode are never patched to guess new IDs.

## Validation and limits

The final object is byte-identical to the object in `kvm-08`; U's metadata
and the nominal-type repair advance verification without changing its
instructions. All 152 bodies are compared before/after diagnostic-root and
ELF preparation. Host driver controls cover one ELF root/license, direct
internal calls, unchanged source bodies, legacy single-root compatibility
and duplicate/missing/empty complete-set refusals. Storage-view controls and
two incompatible resolver options are retained. New nominal-ID controls
check ordinary and atomic writes through two distinct typedefs, reject
incompatible source layout and const storage, and preserve all other field
fact tables and source IR. An initial control accidentally used private
initialized globals and exercised the older analysis path; its failed
assertion is retained, and the corrected test uses actual `.ksyms` imports.

Each load attempt uses four KVM vCPUs, 2 GiB and an 8 MiB verifier log. Later
guests wait for TSC calibration and read back `tsc` before and after. The
final failure processes 13,243 instructions under the unchanged 1,000,000
limit, with an untruncated verifier log. One earlier serial export had a
shutdown printk interleaved with base64; the raw serial and exact one-line
recovery are retained and the recovered gzip CRC/tar validate. The runner
now drains serial before poweroff.

A separate native Linux guest runs the existing BusyBox workload to exit 0,
with `tsc` selected before and after. This is a native control only. The
refused component is never run, so differential failures are **unmeasured**,
not zero successful comparisons. There is no per-call cost distribution,
median, tail or zero-overhead result. Whole-set direct binding, one
quiescence/journal transaction and rollback under BusyBox remain unexecuted.
No whole-image compilation/admission batch ran. Retained artifacts are
checked before the two owned build trees are deleted after publication.

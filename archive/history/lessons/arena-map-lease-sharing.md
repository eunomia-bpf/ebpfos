# An exclusive component lease prevented shared arena methods

The [October 12 original CR4 check/CSV](../../archive/experiments/sc-static-calls/NATIVE-INLINE-CR4-20261012.md)
loads both original TLB callers, but `cr4_init` stops at the same exclusive-map
diagnostic with zero processed instructions. Its body is unmeasured; compiling
its exact native read does not discharge data ownership. The complete failed
guest and verifier archive remain under `results/sc-native-inline-cr4-20261012/`;
no lease rule is changed.

Two programs can share an ordinary BPF arena while a project-added component lease prevents the same pair from loading. That failure measures the lease policy, rather than a stock verifier inability to share memory.

## What happened

On October 11, [U's loader repair and extracts](../../archive/experiments/u-imports/map-ownership-20261011.md)
replay three byte-identical complete WK objects in the unchanged `094d11884`
guest: all reject `EBUSY` before repair and admit after. libbpf's internal-map
population remaps `BPF_F_MMAPABLE` data before verification; that live alias
violates the component's exclusive lease even without another program.
Removing only the optional internal-map mapping request preserves ordinary
initialization/freeze and the kernel's ownership checks. Private global state
matches 1,024 separate native records; 393 comparable full-run losses remain
WK's recovery cohort, not measured recoveries. The initial replay mistook a
compressed build log for an executable; corrected content-addressed bytes and
both attempts remain in `results/u-map-ownership-20261011/`.

The [October 13 queued-image copy check/CSV](../../../experiments/p-asm-files/copy-contracts-20261013.md)
repeats this setup failure: six existing REP objects stop with `EBUSY` before
instruction checking. The shared loader cleared internal-map mappings only
when a field table was supplied. Applying that existing setup to every
component control preserves initialization/freeze and ownership checks;
the identical objects then pass three admissions and three expected NULL
rejections. Ordinary loads stay unchanged; zero test cases execute.

The [two remaining U regression replays](../../archive/experiments/u-imports/map-ownership-20261011-regressions.csv)
expose a second layer: removing the mapping lets `init_cea_offsets` reach an
unbounded-offset body rejection (98 instructions); `nr_processes` retains the
same rejection (99). Twelve other original U bodies are already admitted in
completed WK. An earlier ownership stop therefore cannot predict body recovery;
retain both failure stages and the unchanged payload identity.

The first controlled comparison was already recorded at 20:23 UTC on October 1 in [c3784595](https://github.com/eunomia-bpf/ebpfos/commit/c3784595bdec), before the dispatcher and newer-image trials. Its [whole initial report](https://github.com/eunomia-bpf/ebpfos/blob/c3784595bdec/experiments/arena-cross-program/README.md) used a fresh arena for the component-flag pair, avoiding ownership left by the ordinary pair. On Linux `7.1.8-00168-g8d3607b8e544-dirty`, with Clang 18.1.3 and four requested vCPUs, the ordinary writer/reader both returned zero after sharing 11 and 13; the component writer ran but the second load returned `EBUSY` (16). Raw: `results/arena-cross-program-fixed-20261001/{console.log,summary.txt,identity.txt}`. This was a hand-written feasibility probe, not source-derived Linux publication. [c1954e6b](https://github.com/eunomia-bpf/ebpfos/commit/c1954e6b1661) added the single-program dispatcher comparison at 20:25 UTC.

On 2026-10-01, the [complete arena sharing record](../toolchain-before-end-state/arena-compat-probes/arena-cross-program.md) reports an ordinary writer/reader pair sharing values 11 and 13. With component flags, the second load returned `EBUSY`; a single-program dispatcher worked. The result repeated on a newer image. Closing the writer FD still gave an immediate `EBUSY`, while a one-second-later retry succeeded with the state retained. A userspace mapping also excluded component loading in both tested directions. Evidence: [af7ff746](https://github.com/eunomia-bpf/ebpfos/commit/af7ff746), `results/arena-cross-program-{mux,current,handoff-extracted,mmap}-20261001/`.

On October 4, [ab5cd111](https://github.com/eunomia-bpf/ebpfos/commit/ab5cd1113af9216692ad889adebabb68d0c6e7c4) recorded 869 emitted objects from 1,031 roots, 204 admissions in the complete nine-guest load, and 205 individual admissions. The additional `alloc_fs_context` used unchanged object bytes: its full-batch load failed with `-EBUSY` from a map lease, then a focused four-vCPU guest admitted it. The [whole status at that commit](https://github.com/eunomia-bpf/ebpfos/blob/ab5cd1113af9216692ad889adebabb68d0c6e7c4/experiments/m2-busybox-set/STATUS.md) cites `results/m2-i-map-export-pinned-20261004/` and the retained `selected205/` under `/workspaces/canonical/20261004-f696333e3/`. The same record separates I's 123-object map-export diagnostic, which added no emission or admission, from this focused-load reconciliation; the 205-object selection had not been composed. The [restore script](https://github.com/eunomia-bpf/ebpfos/blob/ab5cd1113af9216692ad889adebabb68d0c6e7c4/experiments/m2-busybox-set/restore-selected-payload.py) checks the focused and full-load payload bytes before promoting the individual verdict.

On October 6 the [component PUSHF regression](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/p-planner/PUSHF-COMPONENT.md), committed in [4ed6d66d](https://github.com/eunomia-bpf/ebpfos/commit/4ed6d66d), initially reused an exclusively owned map and failed the fixture for that reason. A mapless fixture isolated the intended kfunc registration comparison: three marked component shapes changed from reject to admit, while restricted shapes remained rejected. Raw attempts and completed guests are retained in `results/p-pushf-component-20261006.tar.gz`. These were admission/emission observations, not execution: the selected configuration lacked test-run. Giving the diagnostic unnecessary shared storage mixed lease policy with opcode availability; removing that storage costs little and isolates the real question without weakening stock semantics. A mapless fixture cannot establish actual shared-state safety or BusyBox gain. Detect this by comparing map ownership/FD lifetimes before treating a second load failure as an instruction-contract failure.

The October 11 [early WK checkpoint and CSV](../wk-runs/wk-early-ready-20261011T0326.md) finds the same L1 ownership boundary on ordinary generated maps: `in_gate_area` and `topology_get_logical_id` return `EBUSY`, print `map is exclusively owned by another BPF program`, and process zero verifier instructions. Separate fresh individual guests repeat both exact object/loader/image/BTF/authority observations, so concurrent cohort loading alone does not explain them. Neither body is checked. The reporting parser previously selected the following statistics line; it now preserves the actual ownership diagnostic and its own normalized cause. This is a reporting repair, not a lease-policy change or evidence that retrying after a delay succeeds in these cases. Complete raw triplets, serials and 152 host tests are cited in that analysis.

The October 11 [PTE execution fixture](../../../experiments/proto/archive/native-abi/pte-preserve-jit/analysis.md)
repeats the optional internal-map alias stop in attempt 04: `EBUSY`, zero
processed instructions. Removing only `BPF_F_MMAPABLE` reaches body checking.
After successful admission, attempt 07 stops at the initial userspace map
update before attaching; the controller records return 7, without errno.
The component's external-write exclusion explains that refusal. Initializing
PID/range inputs before loading and reading cumulative counters afterward
retains the ownership gate and permits the final 1,024 compiled PTE stores.
Raw `results/proto-pte-preserve-jit-20261011-{04..09}/` keeps the failures and
the successful execution distinct. A private diagnostic counter map is not
the lifetime representation of a Linux page table or a multi-method component.

## Root cause

The October 11 [full WK loss partition and named CSV](../wk-runs/wk-20261011T020934Z-admission-losses.md), raw `results/wk-20261011T020934Z/admission-losses/`, expands the two early repeats to 393 ownership stops among 414 original admission losses. Only 18 losses have named body rejections; 395 are unchecked and one is uncompiled. The same image/BTF now uses the field-authority loader, whose preparation sets the component flag. That is a changed checking context, not evidence that the 393 bodies newly fail stock instructions. The readback does not isolate a map lifetime cause or demonstrate any loading-recipe repair; exact names, complete-object comparisons and raw messages remain available before choosing a fix. Keeping the unmeasured ownership cluster visible preserves the real safety boundary instead of removing the component flag or relaxing verification to recover a count.

The record attributes the second-load refusal to L1's exclusive map lease. Inference: treating map ownership as program ownership conflated a state object's lifetime with the lifetime of one method. FD closure was not immediate retirement of the program's lease.

The October 4 evidence isolates the load context rather than a compiler repair: identical program bytes gave different outcomes when the earlier map owner was present. Inference: summing individually admitted methods would conceal a publication conflict if that total were labeled as a complete load. The recorded lease attribution does not establish a stock verifier rejection of the source body.

## Options and trade-offs

A dispatcher avoids the lease conflict with little work, but combines verification and loading and says nothing about a full Linux object's behavior. A package-wide lease could allow multiple methods while excluding userspace mappings, at the cost of a coherent package lifetime and retirement protocol. Neither option turns arena confinement into typed memory safety. Today's in-place BTF memory and compiled component calls avoid that compatibility architecture and copying, but still require object lifetime and switching analysis; no performance advantage was measured here. See [the design](../../../docs/design.md).

Keep individual and complete-load totals separately: this costs little reporting work and preserves the useful verifier result without claiming that the methods can coexist. A focused retry diagnoses the lease but does not establish Linux object lifetime, composed behavior or performance. Changing program order might avoid one observed conflict cheaply but would leave package ownership unexplained. A proper common state lifetime costs compiler/runtime work and fits today's compiled-component design; relaxing verification or treating a focused success as full publication would not resolve that ownership problem. These alternatives follow from the October 4 comparison, rather than a measured implementation of a replacement lifetime scheme.

## Decision and rule location

[Design, Not part of the design](../../../docs/design.md) retires arena compatibility tiers. The observed sharing restriction is a historical L1 policy fact, not an open requirement to restore the lease. General state/code lifetime remains part of Design Safety.

The October 4 status explicitly published `205 individually` alongside `204` in the complete load and marked composition unmeasured. [Design Measurement and Safety](../../../docs/design.md) now require scoped admission evidence and coherent component state lifetime; its retirement of arena compatibility means the old lease need not be restored.

## Notice it early

Compare ordinary and component-flag loads on the same image, and distinguish FD closure, map retention and actual retirement. A successful one-program test cannot establish multi-program publication.

When a full load loses an individually admitted object, compare the unchanged payload, errno, earlier map owners and their lifetimes before investigating verifier instructions. Report the full-load result alongside the focused result, as in the October 4 status, and keep both separate from executed replacements.

## Related lessons

[Arena confinement](arena-confinement.md), [function and type safety units](../../lessons/function-type-safety-units.md), [RCU publication and retirement](../../lessons/px1-rcu-publication-retirement.md).

The [typed operand-store control](../../archive/experiments/u-imports/cpu-pointer-stores-20261011.md)
repeats both sides of the exclusive map contract: its second load rejects a
shared writable map, then userspace updating a successfully owned map refuses.
The diagnostic now gives each loaded program its own map and generates its
inputs inside that owner. No kernel ownership rule changes. Both failures
and the final 2,048 separate-native store comparisons remain compressed.

RT's [October 12 publication differential/CSVs](../../archive/experiments/rt-component-runtime/kfunc-analysis.md)
repeats the optional-mapping failure in raw runs `04` and `05`. Assigning the
map to its exclusive entry alone still returns `EBUSY`. Clearing only the
internal map's `BPF_F_MMAPABLE` request admits the same component in run `06`
and preserves ownership checks. Run `07` then matches 16,384 complete min/max
observations with separate native execution; the intervening SYSCALL
`repeat=1` diagnostic admits code but executes no compiled call.

The [typed entry differential/CSV](../../../experiments/v-verifier/TYPED-ENTRY-GROUP-20261014.md) loads its actual source body, then the initial private-input map update fails (guest return11) before source calls. Guessing an eight-byte map next fails selection (return10); the emitted scalar is four bytes. Pre-load initialization of that actual input completes 4,096 separate-native same-task comparisons without changing map ownership. Raw failed/final guests remain under `results/v-typed-entry-group-20261014/differential/`; no errno beyond those observed returns is inferred.

## Unpublished candidate maps, 2026-10-14

The [RT candidate cleanup/CSVs](../../archive/experiments/rt-component-runtime/native-entry/prepare-analysis.md)
repeats the ordinary writable-map ownership boundary. Runs03/04 stop at the
first duplicate load with EBUSY; run04 reads an empty, non-recovering journal
before that attempt. Run05 gives the candidate fresh maps, releases its three
program FDs on a real verifier refusal, then receives EBUSY when immediately
retrying the same maps. Deferred program retirement explains that second stop
(inference); FD closure alone is not a retirement observation. Run06 retains
an explicit already-owned-map control: EBUSY, the exact ownership diagnostic
and zero processed instructions. Both the preparation and its retry own fresh
maps. The retry reuses descriptor102, while a stale epoch refuses to close it.
Map/BTF descriptors remain separately owned by object preparation; the product
program journal claims neither complete preparation nor physical reclamation.
No ownership rule changes and no delay is used as a reclamation proof.

## A live component's test gate refused host writes, 2026-10-14

The [BusyBox wait runtime check/CSVs](../../archive/experiments/rt-component-runtime/native-entry/wait-analysis.md)
loads both new actual-entry programs, then its diagnostic tries to reset a
release flag through `bpf_map_update_elem`. The first write returns EPERM in
`results/rt-busybox-wait-20261014-05/`; no wait switch completes. L1 excludes
external writes once a component owns the map, including a private test flag.
The ownership check stays. The corrected test reads a blocked release signal
in the controller, independent of the held child's waiting parent; immutable
masks are initialized before loading.
Its two direct negative controls retain EPERM and unchanged observation maps.
This changes the diagnostic protocol, not component data authority or the
production call path. Host-writable live gates cannot establish the compiled
component's ownership contract.

## Diagnostic storage shared by two real entries, October15

The [RT direct-member differential/CSVs](../../archive/experiments/rt-component-runtime/native-entry/anon-member-analysis.md) retains original is_mergeable_anon_vma below two already replaced VMA entries. Run02 admits the left root, then the right root rejects the shared writable observation map at0 processed instructions. This is an observation ownership conflict, not a source-body instruction rejection. The diagnostic observes a separate original-member copy only through the left closure; the right closure keeps its unobserved original. Final actual roots admit without changing L1 ownership, and64 native-matching fork/remap topology cases plus eight held nested calls pass. Private counters are not shared source-global state: this repairs measurement construction and supplies no general multi-entry shared-storage lifetime contract. Raw results/rt-busybox-anon-member-20261015-02/ retains the initial refusal.


The October15 [erased-input interface differential](../../../experiments/v-verifier/ERASED-OBJECT-INPUTS-20261015.md) first refused its private observation map with EBUSY: default internal MMAPABLE flags conflict with component ownership. Clearing that diagnostic flag before load retains ownership semantics. The failed attempt receives no execution credit; final observations use the admitted owned map. Raw results/v-erased-object-inputs-20261015/differential/ retains the refusal.


The [101-record selector cost/CSVs](../../experiments/proto/archive/typed-memory/sched-record-array-checks/analysis.md)
repeats the exclusive-map setup trap: a component-marked multi-program fixture
shares one private read-only table and the next program refuses EBUSY with
zero processed instructions. No timing windows or per-program admission
counts are credited from that failed object. The final ordinary sleepable
syscall fixture retains read-only storage and checked max100 contracts;
69 programs admit, three invalid callers refuse and1,959,552 timed calls
complete. This prices the ordinary selection shape, not component data
sharing. The104 main source attempts retain their original component flags,
write tables and verifier obligations; no ownership or checker rule changes.

The [October26 C interface controls/CSV](../../experiments/compiler/p-verifier-scope-20261026/registration/analysis.md) repeat this with one component and its libbpf-created observation map. Clearing MMAPABLE before load avoids the external mapping; readback uses map lookup. The original zero-instruction EBUSY remains raw, and the corrected component executes 2,048 callback comparisons without changing kernel ownership rules.

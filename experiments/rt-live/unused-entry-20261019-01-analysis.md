# Keep admitted unused address words scalar at native entries

Raw: `results/rt-unused-entry-20261019-01/`. The shared
`tools/rt.py source` → `batch --interface named` pipeline now links
**umount_check at its real fs/dcache.c entry, with16 observed BusyBox calls**.
The frozen checked union gains one name,3,623→3,624; this is a scoped union
delta, not a claim that all those functions ran together. Scheduler gain0.
[Counts and scope](../../archive/experiments/rt-live/unused-entry-20261019-01-data/summary.csv),
[checked entry/call receipts](../../archive/experiments/rt-live/unused-entry-20261019-01-data/after/live/functions.csv).

The independently admitted body already represented its unused first input
as integer64. Native packet restoration instead rebuilt that input as void*,
discarded its physical attributes and passed a constant to the old body.
The prepared entry emitted and passed its cold native audit, but actual
BPF_TRACE_REPLACE loading rejected `arg#0 reference type('UNKNOWN ') size
cannot be determined` and `Caller passes invalid args into func#1`.
The generic C++ restoration now preserves the scalar register, its physical
debug/BTF type and attributes, at the original native register position.
It keeps the saved logical source signature and argument-producing effects.
Only an already scalar integer64 formal with no executable users qualifies;
used words, additional declaration contracts, special calling conventions and
layout conflicts retain their existing refusals. This adds no pointer
capability, verifier rule, budget change or instruction to the call path.

This step starts with the complete89-name historical result-refusal class
still unlinked in the frozen ledger. A read-only current-image BTF census
finds86 pointer results, which remain unsupported, and3 enum/scalar results.
The kernel's enum support was already landed; RT does not claim that rule.
All3 eligible names are freshly compiled from the original configured source:
2 compile,1 independently admits. irq_forced_thread_fn stops at actual
LEA64r assembly requirements; handle_irq_event_percpu lacks the registered
__handle_irq_event_percpu import. Only umount_check reaches entry loading.
[Entire class](../../archive/experiments/rt-live/unused-entry-20261019-01-data/native-result-class.csv),
[all selected outcomes](../../archive/experiments/rt-live/unused-entry-20261019-01-data/outcomes.csv).
The larger argument-zero group remains a separate contract problem: native
void pointers do not establish stronger compiled object requirements.

The exact same admitted source and image feed before/after preparation;
the after runtime-tools overlay replaces only register-entry-tested.
Both native/compiled pairs boot real KVM with4 CPUs/4GiB. Before links0;
after links1, unlinks it, rolls back to the compiled target and rolls back
again to native:1→0→1→0. All5 entry-byte checks match, including the two
direct relative jumps and final native restoration. Each pair runs one
separate native and five compiled-guest workload windows. Each window
performs8 ramfs mount/unmount cycles,8 expected busy-unmount refusals with a
held alias descriptor, and8 retained-data checks. Every exit succeeds and
all5 compiled outputs equal the separate native output byte for byte.
The two active windows account for16 sampled compiled calls. These are
aggregate workload comparisons, not individual function return/state
differentials. Switching occurs between completed workload windows; arbitrary
in-flight kernel-stack quiescence is not demonstrated here. Completed effects
are retained; no migration or effect inversion is claimed.
[Transitions](../../archive/experiments/rt-live/unused-entry-20261019-01-data/after/live/named-commands.csv),
[workloads](../../archive/experiments/rt-live/unused-entry-20261019-01-data/after/live/named-workload.csv).

Five KVM boots run in total:one source-check guest plus the two paired
workload runs. Both arms use the same L1-enabled Linux7.1.8#6 image from
kernel7bd44b7b7660; native is a separate boot without the target program,
not a newly built upstream-stock image. LLVM18.1.3 and inherited verifier
settings, including the disclosed2,048-subprogram cap versus upstream256,
remain unchanged. The after guest pair takes17.993s, equivalent to200.08
new links per guest-hour for this one-entry cut. That interval includes
staging/boot/execution/export and excludes compilation,preparation and report
readback; it is not a sustained linking-rate or per-call measurement.
**Per-call median/tail remain unmeasured.** No timing study is added.

The CLI and automatic pass pass38 host controls and25,220 independent native
return/state comparisons, including arbitrary unused address bits, emitted
integer BTF, preserved bounds/context tags, packet permutation, retained
private storage and refusal without mutation. Host checks are diagnostics;
the KVM pair supplies the execution claim. An initial plugin build used
non-PIC static libbpf and failed at the linker; the retry uses system shared
libbpf. A borrowed old cold auditor rejected the existing address-word test;
the current auditor passes. Two old test assertions expected the erroneous
pointer reconstruction and are updated to check scalar IR/BTF. Initial
ledger lookup and compressed-catalog readback mistakes remain in raw records.
Captured commands originally wrote alongside the earlier result-class run;
only this step's30 new records were moved to the cited dedicated directory.
Earlier published result-class records remain unchanged.

Extract with:

```sh
python3 experiments/rt-live/unused_entry_analyze.py \
  --raw results/rt-unused-entry-20261019-01 \
  --out archive/experiments/rt-live/unused-entry-20261019-01-data
```

The positive packaged per-process policy benefit and capability-retirement
checks remain in their preceding analyses. This additional real-entry link
does not establish independent compiled mutable algorithms, joint effect
rollback or full PoCs5/6 acceptance.

After b0da5edeb reached origin/main, retired1,501 regular files/31,730,008 logical bytes and24 own symlinks from this completed step. CRC/SHA-checked inputs.zip and outputs.zip retain the exact scoped inputs,source snapshots,failed diagnostics and KVM exports. All25 evidence CSVs reproduce byte-for-byte after expanded-original removal,with0 new compiler/KVM calls. The earlier result-class evidence and borrowed images/tools remain unchanged. Both RT build roots stay below3GB. [Retirement/readback](../../archive/experiments/rt-live/unused-entry-20261019-01-data/retirement.csv). Restore both ZIPs at the repository root with unzip to retain executable and symlink modes;borrowed SDK/image paths are still required for a fresh execution.

On the subsequent accepted-generation step `a804e09a5`, retired this run's
pushed outputs.zip (2,598,454 bytes), the largest inactive
RT output archive, after25 core reader CSVs reproduced byte-for-byte. inputs.zip,
analysis and committed extracts remain;earlier full output-replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/memory-generation-20261019-01-data/retirement.csv).

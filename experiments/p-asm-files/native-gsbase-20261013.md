# Original GS register envelopes

Raw: `results/p-native-gsbase-20261013/` (compressed, retained).
[Pairs CSV](native-gsbase-20261013.csv), [summary CSV](native-gsbase-20261013-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Register original GS read/write and `current_save_fsgs` envelopes | WK pending; three native dependencies supplied | One GS family: 4,096 compiled observations match 1,024 native cases; zero GS/restore/IF guard differences |

The original public bodies provide IRQ save/restore and CPU-feature selection
around the private, unchanged `noinstr` helpers. Each helper retains both
SWAPGS instructions. `current_save_fsgs` is the guarded snapshot used by
`copy_thread`; its actual `void(void)` prototype is checked. Three canonical
original bodies import as declarations. This is not original eBPF admission.

The writer's existing generic scalar contract permits low canonical values
through `0x7fffffffffff`; no GS value grants memory access. Eight direct load
controls pass: read, maximum write and snapshot admit; noncanonical/unbounded
writes, missing destructive-call permission and ordinary imports reject.

Independent four-CPU, 1-GiB KVM boots run the original-header family natively,
then its compiled eBPF logic. Both report FSGSBASE=1, FRED=0, XenPV=0. Cases
include bit-46 values and restore the original GS and IRQ state before returning.
Both owned 240-second guests complete, request power-off, and are reclaimed.
Snapshot field contents and asynchronous entry/NMI behavior are unmeasured.

Frozen 30-import image `.build/p-native-gsbase-20261013/image`
(`9a68174c0fe0`) reuses existing Linux objects and the unchanged L1 verifier;
new registrations are kernel `bc6c3a057`. Five later SC IPI imports are excluded.
The native oracle initcall is enabled only in its separate boot. No new
KOperation or whole-image eBPF batch runs; WK's active/queued inputs stay fixed.

For SC/WK: private GS calls in `__switch_to` remain a source-context obligation.
Their saved source reach (13,165–13,166 compiled ancestors) overlaps and does
not predict gains. The historical BusyBox read-helper blocker reaches 842 paths.

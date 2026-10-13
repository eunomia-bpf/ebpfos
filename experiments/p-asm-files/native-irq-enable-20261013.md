# Original IRQ-enable boundary

Raw: `results/p-native-irq-enable-20261013/` (compressed, retained).
[Pairs CSV](native-irq-enable-20261013.csv),
[summary CSV](native-irq-enable-20261013-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Register original `native_irq_enable`; retain existing source-frame restoration | WK pending; three originals now compile | One balanced IRQ family: 4,096 candidate cases match 1,024 native cases; IF/data differences 0 |

`_raw_spin_unlock_irq`, `_raw_spin_unlock_irqrestore` (both BusyBox paths),
and `_prb_commit` move from STI refusal to BPF emission with their surrounding
logic retained. These bodies were not loaded or executed. WK alone measures
admission/closure; its active batch and queued image remain fixed.

The existing native oracle covers 512 local and 512 nested regions; candidate
execution repeats the nested cases across four CPUs. Full snapshots are
retained; comparisons check IF, restored entry state and the data word.
The candidate calls original header functions. Missing `CAP_SYS_BOOT` and
ordinary imports reject with `-EACCES`; no new KOperation or verifier change.

Frozen 26-import image `.build/p-native-irq-enable-20261013/image`
(`726b8225b451`, registration `0d1a9d8a0`) reuses original objects in place,
including the three already-landed clocks and five APIC bindings. The ELF
registration set contains 26 entries (216 bytes); the earlier report and CSV
count of 21 are corrected by the [idle readback](native-idle-20261013.md).
Seventeen selected prior registered prototypes/tags remain unchanged.
Both 240-second owned guests complete and are reclaimed. Their power-off
requests halt these configurations; host cleanup terminates QEMU.

The attempted external oracle module fails because `CONFIG_MODULES=n`.
The retained built-in native family supplies the separate oracle; no new
per-function fixture or whole-image run was built.

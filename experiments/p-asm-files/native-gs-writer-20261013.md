# Private GS writer registration

Raw: `results/p-native-gs-writer-20261013/` (compressed).
[Key CSV](native-gs-writer-20261013.csv), [all 183 entries](native-gs-writer-20261013-entries.csv),
[66 preparation failures](native-gs-writer-20261013-failures.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Existing BTF-driven registration includes original `__wrgsbase_inactive` | WK pending; 117 registered, one additional | No new per-entry test; one owned KVM boot confirms registration returns zero |

The unchanged 12-byte Linux function retains both SWAPGS instructions. Its
actual BTF is `void(unsigned long)`; registration keeps destructive permission
and the public writer's existing low-canonical scalar maximum. Original
IRQ-disabled, CPU-owned and feature-selected context remains a caller obligation;
this boot does not execute the private kfunc or establish asynchronous entry
behavior. No Linux body, verifier rule or KOperation is changed. The selector
processes all 183 declarations; the same 66 preparation failures remain listed.

WK next-boundary image: `.build/p-native-gs-writer-20261013/image/arch/x86/boot/bzImage`
(`e1949e02a1e8`); BTF/ELF: `.build/p-native-gs-writer-20261013/image/vmlinux`;
frozen list: `.build/p-native-gs-writer-20261013/image/native-list/linux/ebpfos_native_set.def`.
It reuses the queued bulk image's retained archive without copying canonical
inputs. One four-CPU/1-GiB guest has a 240-second timeout, parent/process-group
ownership and end-of-test power-off; its exit and reclamation are recorded.
WK's active image remains unchanged. Its [699 compiled BusyBox paths reaching
this helper](../../archive/history/wk-runs/wk-native-gs-boundary-selection-20261013.md)
are overlapping source reach, not predicted admission gains.

P's earlier caller reports now use WK's primary ranking: missing compiled
dependencies (179), indirect targets (44), small-return ABI (9), buffer authority
(7). The retained 179 object-opening failures are a later-stage observation;
the committed declaration repair does not discharge missing dependencies.

An initial evidence-packaging path error is retained; its correction changes
no image or guest result.

# Native FPU boundaries

Raw: `results/p-native-fpu-boundaries-20261012/` (compressed diagnostics).
[Key CSV](native-fpu-boundaries-20261012.csv).

| Rule / original native boundary | Functions newly admitted | Differential test |
|---|---:|---|
| Task-state save / restore: `save_fpregs_to_fpstate`, `restore_fpregs_from_fpstate` | 0 claimed | Pending SC/WK; two-image BTF signature readback only |
| Kernel FPU ownership: `kernel_fpu_begin_mask`, paired `kernel_fpu_end` | 0 claimed | Pending SC/WK; source phase/IRQ requirements retained |
| Independent supervisor state: `xsaves`, `xrstors` | 0 claimed | Pending SC/WK; initialized dynamic extent and independent mask required |

WK's saved graph reaches save, begin and restore from **843 / 842 / 841**
historical BusyBox roots. Counts overlap. These are boundary candidates for
SC/WK, not additions to the declared set or projected gains. Kernel FPU end
already compiles; its ownership pairing remains necessary.

The scoped C++ [reader](../../tools/componentizer/native_set/boundary_census.cpp)
finds six signatures and three static record layouts in canonical BTF and
fixture-free L1 #23; all selected descriptions agree. `fpstate` is statically
4,160 bytes with `regs` at 64; `xregs_state` has a 576-byte prefix and flexible
tail. Actual allocation follows configured xfeatures, not those static sizes.
Keep native alternatives, XFD updates, fixups and FPU ownership. Do not use
the independent-component API as a task-state replacement or expose unpaired
begin/end calls without the source context requirements.

Host diagnostics only: no compiler lowering, registration, guest or new
KOperation. Default pahole 1.25 exits zero while warning on 376 kind-17 tags;
the libbpf reader supplies the checked descriptions. A missing-header build
refusal is retained as a diagnostic rerun. Canonical inputs were read in place.

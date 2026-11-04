# Permanent per-CPU producers preserve direct native calls

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| BTF-generated, CPU-bounded producer for each permanent native per-CPU struct | 0 originals observed; WK pending | 720,896 address pairs match in KVM guest userspace; 1,536 kernel boundary calls pass |

Advanced **103 bindings**, retained **7,218** prior prototype graphs/tags,
lost **0 bindings**. All 234 source per-CPU symbols retain identical native
addresses and sizes. [Bindings](bindings.csv), [checks](checks.csv),
[prior prototypes](prior-btf.csv), [layout](percpu-layout.csv).

The generator checks complete source/BTF storage identity and permanent native
definitions. Its native producer bounds the CPU against both the actual offset
array and `nr_cpu_ids`, returning NULL on failure. Existing verifier rules then
establish the returned object's lifetime; its pointer fields gain no new rights.
The compiler preserves nullable results, subobject offsets and the existing
initialization-phase gate. Other cases retain their current lowering.

The final PoC obtains the original `runqueues` instance, checks NULL and calls
native lock/unlock directly. It admits at 14 processed instructions with valid
local BTF. The JIT has 22 non-padding instructions, three native `E8` calls,
zero BPF forwarders and no frame-slot loads/stores; `%rbx` is saved/restored
with two push/pop instructions. [Every instruction](jit-instructions.csv).
This PoC supplies no new original-scheduler admission, activation or timing.
The previously rejected forwarding removal remains in the
[original instruction audit](../scheduler-instruction-audit-20261016/analysis.md).

WK/RT handoff: `.build/p-native-binding-bulk-20261014/cpu-instances/image-04`,
[complete compiler definition](../../../../experiments/p-asm-files/native-cpu-instances-20261016.def).
Image `7619d6a242d9` registers 7,321 IDs, registration=0.
This L1 diagnostic retains the historical **2,048-subprogram limit**; no
stock-256 replay is claimed. [Identities](identities.csv).

Raw: `results/p-cpu-instances-20261016/`, including setup failures and the
earlier optional-BTF fallback. Final credit uses only `cpu-instances-final`.

Retired 814870528 allocated bytes (1604 files) after `2bc0f8bb8` was pushed; retained the handoff image, aggregate, registration objects and native IR. [Removal extract](retirement.csv).

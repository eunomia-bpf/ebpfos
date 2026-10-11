# Original-layout GS arithmetic — 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Generic GS INC/DEC/ADD/SUB, 32/64 bits; ZF/SF; original BTF symbols and exact source write footprints | **2 focused global admissions:** canonical `account_user_time` (31 processed instructions), `account_guest_time` (53). **WK gain pending.** 34 unique KVM controls pass: 24 valid forms, 10 required refusals. | **1,024/1,024** source records match native Linux in a separate four-CPU guest, including wraparound, ZF/SF and neighboring bytes. |

Kernel **e87ba7d05** was pushed before its parent gitlink. Native emission has
one GS memory arithmetic instruction; stock selection plus the identical
read/modify/write proves access. INC/DEC keep their opcode and carry behavior.
The compiler branches only on an existing source boolean/select index. Exact
RMW destinations, fixed-vector u64 lanes and constant PHI/select destinations
feed the existing per-global field table; stored-value facts remain unknown.
Scalar CPU writes, pointer arithmetic, missing/other-global authority and bad
origins/bounds still reject. Annotations **0**; limits unchanged.

Raw: `results/u-percpu-arithmetic-20261011/`, compressed and retained. LLVM
18.1.3/pahole 1.31; candidate image `145e25bced0a`, canonical native image
`b068d04e3e74`, config `758a32380d2a`. The diagnostic image is kernel base
7b676bf60 plus this patch and the private instruction-family storage from
`percpu_store_storage.c`; that carrier is excluded from the kernel gitlink.
Canonical IR/BTF/images were read in place. The two canonical loads retain
independent globals and their existing 2,368-byte writable-memory argument
ABI; they are load-only, not executions of Linux time accounting or a proof
of its callers' object contracts. Full-image acceptance belongs to WK.

[Every verifier message](percpu-arithmetic-20261011-verdicts.csv),
[all six canonical load attempts](percpu-arithmetic-20261011-selected.csv),
[native comparisons](percpu-arithmetic-20261011-differential.csv),
[19 host decoder/address diagnostics](percpu-arithmetic-20261011-host.csv),
[actual identities](percpu-arithmetic-20261011-identities.csv).
The first build accidentally used default GCC/pahole and lost symbol BTF;
its refusals are retained diagnostics. Prepared inventory IDs also selected
different original names; corrected extraction uses names. The first source
load rejected a missing vector-lane permission. A reused loader helper lacked
the already-landed final-name decoder and dropped canonical authority rows;
rebuilding it restored `account_user_time`. `account_guest_time` then rejected
its joined array destinations until their exact source constants were retained.
All failed attempts remain alongside the corrected verdicts. The source field
table is byte-identical before and after the final constant-join extension.

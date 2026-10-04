# BusyBox matching-image set (canonical)

**Current cohort:** 1,031 distinct BusyBox-executed functions and 109,968 traced calls, all exact joins to the linked IR from the same four-vCPU KVM image. Linux `f696333e3`, Clang/LLVM 18.1.3. The fixed [function table](canonical-executed.tsv) and [input manifest](canonical.json) pin the guest image SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f` and linked IR SHA-256 `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`. Raw trace and four-CPU no-loss checks: `results/m2-canonical-f696-20261004/trace/`.

Image, linked IR, `vmlinux`, linker map, BTF, config, guest feature bits, unique native symbol addresses, bound pairs, KOperation IDs and the baseline source form table persist under `/workspaces/canonical/20261004-f696333e3/` with hashes in its `artifacts.json`. The config enables full Clang LTO, BTF, ftrace, and the L1 substrate. `canonical.py` verifies the image and IR bytes before a compiler run. Arena compat provides isolation, not verification; synthetic-entry admission is not live replacement.

**Previous cohort:** 999 functions / 107,108 calls on Linux `515e6c58c`; standard closure compiled 260 and the stock verifier admitted 101, while lane I's separate typed-dispatch run compiled 276 and admitted 109. These counts have a different image and denominator and must not be compared with the new cohort. Previous rows, first-failure residue and hub rankings are archived in [the 999-function history](../../docs/history/m2-busybox-set-999-cohort.md).

## New-cohort full-set rounds

| Landing / mode | BPF compiled | Stock verifier admitted | First failures and hub table |
| --- | ---: | ---: | --- |
| `b691a797` standard closure, complete | 265/1031 | 101/1031 | Ordinary phase 265/95; 84-function dead-entry retry +0/+6. First failures: x86 737, external BTF 78, pointer type 34, invalid access 33, inline asm 23, unknown opcode 12, reject 6, LLVM 2, call ABI 2, libbpf open 1, memcpy 1, backend 1. [Hub table](hubs/b691a797-closure.tsv), [x86 split](residue/b691a79765ff.tsv); four four-vCPU KVM batches; raw `results/m2-canonical-f696-20261004/standard-b691`. |
| `0679b774` per-function native cut, ordinary phase | 855/1031 | 140/1031 | Paired with closure's ordinary 265/95: +590 compiled, +45 admitted. First failures: pointer type 369, libbpf open 178, x86 94, invalid access 63, reject 46, external BTF 33, LLVM 21, inline asm 19, load failure 14, unknown opcode 12, codegen 11, return ABI 10, call ABI 8, memcpy 6, backend 6, entry 1. [Hub table](hubs/0679b774-cut.tsv), [x86 split](residue/0679b7746aae.tsv); nine four-vCPU KVM batches; raw `results/u-closure-20261004/canonical-cut`. |
| `7650a00e` GS INC/DEC lifter, standard closure | 265/1031 | 95/1031 | +0/+0 against the preceding ordinary closure; x86 first failures 737. [Hub table](hubs/7650a00e-closure.tsv), [x86 split](residue/7650a00e406d.tsv); three four-vCPU KVM batches; raw `results/p-asm-lifter-20261004/gs-unary/canonical`. |


## Current-cohort closure hubs (preflight)

The first standard round's preflight has **737** roots stopped at an unmapped x86 operation: **94** in the root body and **643** solely through a direct-call callee. Each root appears once under its first blocking callee; these are compiler preflight stops, not verifier outcomes. Full [119-hub table](hubs/b691a797-closure.tsv), from `results/m2-canonical-f696-20261004/standard-b691/preflight.tsv`.

| Blocking callee | Roots blocked | First form class |
| --- | ---: | --- |
| `_raw_spin_unlock_irqrestore` | 236 | `opcode:sti` |
| `queue_delayed_work_on` | 54 | `opcode:pushf` |
| `vprintk_emit` | 36 | `opcode:pushf` |
| `___slab_alloc` | 34 | `opcode:pushf` |
| `_raw_spin_unlock_irq` | 34 | `opcode:sti` |
| `call_rcu` | 34 | `opcode:pushf` |
| `queue_work_on` | 32 | `opcode:pushf` |
| `__schedule` | 18 | `opcode:cli` |
| `flush_tlb_mm_range` | 18 | `opcode:invlpgb` |
| `get_page_from_freelist` | 11 | `opcode:pushf` |

The cut leaves **94** x86-stopped roots, all blocked in their own bodies; its [94-row hub table](hubs/0679b774-cut.tsv) replaces the closure's 643 callee-only stops. The cut's [per-root native-call table](../../results/u-closure-20261004/canonical-cut/native-call-sites.tsv) counts 3,428 static dispatch sites in 855 compiled objects and 266 in 140 admitted objects; these are not observed workload calls.

`run-current.sh` selects lane I's typed pass with `M2_TYPED_DISPATCH_PLUGIN` and matching-image `M2_NATIVE_ADDRESSES`; `M2_CUT_NATIVE_CALLEES=1` selects U's cut through the committed driver, with that same typed pass when supplied. Each completed round gets a first-failure split and a hub table ranked by roots blocked.
- `0679b7746aae` (pass `b691a79765ff`, driver `0679b7746aae`, sections on, guest features `b10f15f42304`): compiled **855/1031**, stock verified **140/1031** (ordinary 855/140; dead-entry retry +0/+0); vs prior +590 compiled / +39 verified; first failures: verifier_pointer_type=369, libbpf_open_failed=178, unmapped_x86_operation=94, verifier_invalid_access=63, verifier_reject=46, unresolved_external_btf=33, llvm_error=21, unmapped_inline_asm=19, libbpf_load_failed=14, verifier_unknown_opcode=12, codegen_failed=11, bpf_return_abi=10, bpf_call_abi=8, builtin_memcpy=6, backend_select=6, entry_failed=1; x86 opcode/section split: opcode:pushf=33, section:.altinstructions=21, opcode:cli=9, section:__ex_table=7, opcode:sti=5 ([all](residue/0679b7746aae.tsv)); 9 four-vCPU KVM batches; raw `results/u-closure-20261004/canonical-cut`. Arena compat isolates; it does not verify.
- `7650a00e406d` (pass `b691a79765ff`, driver `unrecorded`, sections on, guest features `b10f15f42304`): compiled **265/1031**, stock verified **95/1031** (ordinary 265/95; dead-entry retry +0/+0); first failures: unmapped_x86_operation=737, unresolved_external_btf=84, verifier_pointer_type=34, verifier_invalid_access=33, unmapped_inline_asm=22, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, llvm_error=2, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: opcode:pushf=303, opcode:sti=279, section:.altinstructions=46, opcode:cli=29, opcode:shrl=26 ([all](residue/7650a00e406d.tsv)); 3 four-vCPU KVM batches; raw `results/p-asm-lifter-20261004/gs-unary/canonical`. Arena compat isolates; it does not verify.

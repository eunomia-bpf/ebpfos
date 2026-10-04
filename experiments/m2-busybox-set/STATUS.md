# BusyBox matching-image set (canonical)

**Current cohort:** 1,031 distinct BusyBox-executed functions and 109,968 traced calls, all exact joins to the linked IR from the same four-vCPU KVM image. Linux `f696333e3`, Clang/LLVM 18.1.3. The fixed [function table](canonical-executed.tsv) and [input manifest](canonical.json) pin the guest image SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f` and linked IR SHA-256 `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`. Raw trace and four-CPU no-loss checks: `results/m2-canonical-f696-20261004/trace/`.

Image, linked IR, `vmlinux`, linker map, BTF, config, guest feature bits, and unique native symbol addresses persist under `/workspaces/canonical/20261004-f696333e3/` with hashes in its `artifacts.json`. The config enables full Clang LTO, BTF, ftrace, and the L1 substrate. `canonical.py` verifies the image and IR bytes before a compiler run. Arena compat provides isolation, not verification; synthetic-entry admission is not live replacement.

**Previous cohort:** 999 functions / 107,108 calls on Linux `515e6c58c`; standard closure compiled 260 and the stock verifier admitted 101, while lane I's separate typed-dispatch run compiled 276 and admitted 109. These counts have a different image and denominator and must not be compared with the new cohort. Previous rows, first-failure residue and hub rankings are archived in [the 999-function history](../../docs/history/m2-busybox-set-999-cohort.md).

## New-cohort full-set rounds

| Landing / mode | BPF compiled | Stock verifier admitted | First failures and hub table |
| --- | ---: | ---: | --- |
| `b691a797` standard closure, ordinary phase | 265/1031 | 95/1031 | All 1,031 functions and three four-vCPU KVM batches complete. First failures: x86 737, external BTF 84, pointer type 34, invalid access 33, inline asm 23, unknown opcode 12, reject 6, LLVM 2, call ABI 2, libbpf open 1, memcpy 1, backend 1. [Hub table](hubs/b691a797-closure.tsv); raw `results/m2-canonical-f696-20261004/standard-b691`. The defined 84-function dead-entry retry is running, so this is the ordinary-phase result. |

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

`run-current.sh` can select lane I's typed-dispatch pass with `M2_TYPED_DISPATCH_PLUGIN` and matching-image `M2_NATIVE_ADDRESSES`. When U lands the per-function cut, record closure and cut modes on this same cohort, including native calls per root. Each completed round gets a first-failure split and a hub table ranked by roots blocked.

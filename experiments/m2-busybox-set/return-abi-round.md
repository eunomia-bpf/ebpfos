# Executed BusyBox functions: defined call and return ABI

After the container restart removed the former `/tmp` IR and trace, a pinned
`860ca4a0` Clang 18.1.3 BusyBox LTO image was rebuilt. Its four-vCPU KVM
workload traced 1,021 functions, all exact-name joins to that same image's
IR. The image SHA-256 is `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
The earlier 1,077-name comparative trace used a different image/configuration;
its 30 admissions are not a paired baseline for this round.

| Compiler rules | BPF ELF | Stock-verifier admissions |
| --- | ---: | ---: |
| Control | 80/1,021 | 9/1,021 |
| Defined-call argument packing | 81/1,021 | 9/1,021 |
| Argument packing and defined aggregate-return slots | 82/1,021 | 9/1,021 |

All three arms used the same linked IR, guest image, import pairs and strict
KOperation table; each guest reached `F_GUEST_END`. Argument packing moved
`__zone_watermark_ok` from a BPF call ABI error to a verifier invalid-access
failure. The new generic return-slot LLVM pass moved `timestamp_truncate`
from aggregate-return codegen failure to BPF ELF, then the same verifier
invalid-access class. Its result-slot semantics passed an x86 value test;
the unchanged source closure passed LLVM verification and emitted BPF ELF.
The nine admitted functions were identical in all three arms. Incremental
cost: 95 generic LLVM pass lines and 15 compiler-driver lines; zero effects,
arch headers or target-specific code. Verifier semantics were unchanged.

Raw full runs: `results/m3-busybox-abi-20261002/` (temporary-volume link).
Durable trace, per-function coverage, guest logs, compiler failures, source
fixture, config and hashes: `results/m3-busybox-abi-20261002-evidence/`.
The final first-failure ranking is 898 unmapped x86 closures, 44 verifier
invalid accesses, 38 inline-asm stops, 15 missing external BTF, 7 function
info, 5 line info, 2 pointer types, 2 call ABI and 1 return ABI.
Synthetic-entry verifier admission is not live execution or takeover; arena
compat supplies isolation, not verification. These codegen fixes did not move
the admitted count, so the next metric-focused step needs a generic compiler
or entry-argument change with a plausible path through the stock verifier.

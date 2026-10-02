# Bounded indexed access in the matching-image BusyBox set, 2026-10-02

The synthetic entry-root pass now recognizes constant-length `memcpy` and
indexed GEPs whose entire byte range is proven by LLVM ScalarEvolution to fit
the checked map value. It leaves the source function's loop and memory
operations intact; the pinned kernel's stock verifier checks the emitted BPF.
It continues to reject loaded pointers, ordinary calls and escapes.

| Same 1,021-function selection | BPF ELF | Stock verifier admitted |
| --- | ---: | ---: |
| Previous bounded-root run | 123 | 26 |
| Bounded indexed access | 123 | 27 |

`chacha_block_generic` is the sole gained admission; no compiled object or
admission was lost. Both runs used the same Clang/LLVM 18.1.3 linked IR,
matching image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
pass revision `2ede571f`, form table, KOperation IDs and 4-KiB checked-root
mode. The new pass source is the tested tree object in candidate revision
`ff3e97d59bddabe403dc86d65d11081d96bdff03`. Raw coverage and two
four-vCPU guest logs: `results/r-busybox-root-range-20261002/full/`.
Previous control: `results/r-busybox-roots-20261002/map-linkage-full/`.
The guest logs end in `F_GUEST_END` and show `LOAD_RESULT 0` for the gained
function.

These are standalone synthetic-entry load probes. They do not execute the
native BusyBox call path. The pipe-write slice remains 1/16 admitted and 0%
composed execution. Arena compat state supplies isolation, not verification.

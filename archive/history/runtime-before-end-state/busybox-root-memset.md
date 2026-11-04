# Bounded memset in the matching-image BusyBox set, 2026-10-02

The synthetic entry-root pass now recognizes a fixed-size `llvm.memset` whose
entire destination range fits the checked map value. It keeps the source
function and its memory operation intact. The stock verifier checks the BPF.
Pointer-valued loads and pointer escapes remain ineligible for this root.

| Same 1,021-function selection | BPF ELF | Stock verifier admitted |
| --- | ---: | ---: |
| Previous bounded-root run | 123 | 27 |
| Bounded memset | 123 | 28 |

`init_file` is the sole gained admission. No compiled object or admission was
lost; no other failure class changed. Both runs used Clang/LLVM 18.1.3, the
same linked IR and matching four-vCPU guest image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
pass revision `2ede571f`, form table, KOperation IDs, and 4-KiB checked-root
mode. The tested pass source is in candidate revision `b0e2e949b48e`.
Raw coverage and two completed KVM guest logs:
`results/r-busybox-root-memset-20261002/full/`. Previous control:
`results/r-busybox-root-range-20261002/full/`.

These are synthetic-entry load probes, not live BusyBox execution. The
pipe-write slice remains 1/16 admitted and 0% composed execution. Arena
compat state supplies isolation, not verification.

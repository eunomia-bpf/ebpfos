# BusyBox bounded-root map linkage, 2026-10-02

The generic `all-bounded` entry-root pass attaches a checked 4-KiB array-map
value to eligible synthetic entry arguments. Callback specialization runs
`internalize` after root insertion. It made the `p_entry_root` map static in
eleven objects; libbpf rejected those objects before verifier admission.
The compiler driver now keeps that map public when bounded roots are enabled.

| Matching-image 1,021-function set | BPF ELF | Stock verifier admitted |
| --- | ---: | ---: |
| Bounded-root control | 123 | 24 |
| Public root map | 123 | 26 |

Only `do_output_char` and `__uart_start` changed from libbpf open failure to
admission. No compiled object or admission was lost. Both arms completed two
real four-vCPU KVM guest batches with `F_GUEST_END`. They use the same
Clang/LLVM 18.1.3 linked IR, image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
pass revision `2ede571f`, exact form table, KOperation IDs, and root rule.
Raw: `results/r-busybox-roots-20261002/{paired-baseline,map-linkage-full}/`.

The latest no-root control was 124 BPF / 17 admissions. Bounded roots add
admissions but one object, `__get_pfnblock_flags_mask`, fails LLVM 18 BPF
assembly emission in this pass combination; this linkage fix does not change
that failure. These admissions load standalone synthetic-entry programs;
they are not native BusyBox execution. The pipe-write slice remains 1/16
admitted. Arena compat state provides isolation, not verification.

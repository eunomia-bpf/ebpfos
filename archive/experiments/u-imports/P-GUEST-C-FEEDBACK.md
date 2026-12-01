# U: guest-guided C compile-in, 2026-10-02

Workstream U now reads each submitted object's first libbpf missing-external-BTF
symbol, matches the exact guest ELF to its prior component, and resolves the
symbol against linked C definitions in the same Clang 18.1.3 Kbuild. Only
that component gets the provider's C source added to its compile-in cut.
The mechanism takes guest failures as input; it has no per-import source or
binding annotation.

The prior five-ELF four-vCPU KVM run reported two missing C imports.
`single_open` maps to `fs/seq_file.c`; `mm_get_unmapped_area` maps to
`mm/mmap.c`. The generated mapping is
`results/u-imports-guest-c-37-20261002/guest-c-promotions.tsv`.

| Measure across P's 37 objects | Before | After |
| --- | ---: | ---: |
| Original import occurrences defined by compiled C | 145/346 | 147/346 |
| Unbound cross-subsystem C edge occurrences | 769 | 772 |
| Inline assembly call sites | 5,101 | 5,103 |
| Outcomes | 27 state, 5 codegen fail, 5 ELF | 29 state, 5 codegen fail, 3 ELF |

`single_open` reaches unadmitted `seq_file_cache`; `mm_get_unmapped_area`
reaches four unadmitted static-call/tracepoint globals after its executable
assembly's C targets are retained. The three extra donor edges are newly
exposed calls, not bound native donors or measured runtime `D_L`. The other
35 object outcomes are unchanged. Raw 37-object coverage and state tables:
`results/u-imports-guest-c-37-20261002/`.

A real four-vCPU KVM guest retried the three emitted ELFs on Linux
`7.1.8-00193-g72237ebe70b9-dirty`, image SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
One has an untyped `.text` entry; two load maps but no recognized program.
**Zero programs reached stock verifier admission; none executed or took
over.** Raw: `results/u-imports-guest-c-kvm-20261002/guest.log`.
The guest image is newer than P's IR snapshot, so layout parity is unproven.
Arena compat supplies isolation, not verification.

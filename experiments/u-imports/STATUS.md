# U status (2026-10-03)

- Latest controlled matching-image BusyBox pair: 238→241/993 BPF objects
  (+3 net), 61→61/993 stock admissions. A generic loaded-pointer per-CPU
  `incl` rule yields five path-related objects; two x86 codegen losses on
  other forms remain unexplained. New objects stop at missing external BTF for
  `__SCT__tp_func_contention_end`, before verifier load. Pipe-write slice
  remains 4 compiled, 1 admitted. Raw:
  `results/u-busybox-inc32-20261003/`; details:
  `BUSYBOX-PERCPU-INC32.md`.
- The paired control uses the current committed ABI pass, lifting its
  compilation count to 238 from the older 228; that change is not due to
  this U rule. The matching image and 993 selected functions are the same.
- Previous rounds: unsigned `mull %edx` removed 1,802 preflight closure
  stops but changed admissions 0; wide shift changed totals 0/0; typed
  per-CPU widths changed totals 0/0; the nofault read added one compiled
  and admitted root. Each round has its own `BUSYBOX-*.md` result.
- Synthetic-entry admissions are not live replacement; arena compatibility
  provides isolation, not verifier admission. Next: the highest-ranked
  remaining generic x86 form that can move the pipe-write slice or admissions.

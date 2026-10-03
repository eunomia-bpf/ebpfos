# U status (2026-10-03)

- Latest matching-image BusyBox pair: 245→245/993 BPF compiled,
  61→61/993 stock admissions. Generic old-bit flag classification for
  non-locking `btsq`/`btrq` lowers both exact xarray forms, but one object
  gained and one lost; pipe-write slice remains 4/16 compiled, 1/16 admitted.
  Raw: `results/u-busybox-bitflag-20261003/`; details:
  `BUSYBOX-BIT64-FLAG.md`.
- Previous matching-image BusyBox pair: 241→245/993 BPF compiled (+4),
  61→61/993 stock admissions. Exact atomic add sign-flag lowering uses the
  existing 32-bit KOperation. Four new objects stop at verifier access or
  external BTF failures; pipe-write slice stays 4 compiled, 1 admitted of 16.
  Raw: `results/u-busybox-addsign-20261003/`; details:
  `BUSYBOX-ADD32-SIGN.md`.
- Previous controlled matching-image BusyBox pair: 239→241/993 BPF objects
  (+2), 61→61/993 stock admissions. Generic aligned pointer `xchgq`
  lowering and form recognition permit `_raw_read_lock` and `uprobe_munmap`
  to compile; both stop at unresolved external BTF on guest load. The
  pipe-write slice remains 4 compiled, 1 admitted of 16. Raw:
  `results/u-busybox-ptr-xchg-20261003/`; details:
  `BUSYBOX-POINTER-XCHG.md`.
- Previous controlled matching-image BusyBox pair: 238→241/993 BPF objects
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

# x86 exception-table scalar loads (2026-10-03)

The U section pass now reads the pinned `arch/x86/include/asm/asm.h` and
`extable_fixup_types.h` layout for a single `EX_TYPE_UACCESS` entry attached
to `movb/w/l/q` scalar loads. It replaces the faulting `callbr` with stock
`bpf_probe_read_user` and `bpf_probe_read_kernel` nofault helpers, and branches
to the entry's fixup only if both fail. The type names the exception handler,
not the pointer's address domain: `copy_from_kernel_nofault` also uses type 3.
All other exception entries remain for later lowering. The early pass runs
before machine imports; the existing section pass still runs before P.

The matching 999-function image and IR are the same as in
`SECTION-CONVENTIONS-ALTERNATIVES.md`, with pinned P revision
`33455a62f7e1814dcbfb484e1d00ba9f8b51afa3`, Clang/LLVM 18.1.3, and
the same bound-pair and KOperation tables. The driver decodes IR to run the
early pass only when an exception-table form is present; no-op rewrites use
the original input. Five roots each lowered four scalar loads:
`copy_from_kernel_nofault`, `prepend_name`, `prepend`, `d_path`, and
`prepend_path`. `copy_from_kernel_nofault` and `prepend` emitted BPF and
passed the stock verifier. This is synthetic-entry admission, not live
execution; arena isolation is not verification.

| Canonical run | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Previous alternative pass | 260 / 999 | 94 / 999 |
| Exception-load pass | 260 / 999 | 94 / 999 |

The only row changes were `_raw_read_lock` fail→BPF pass (then unresolved
external BTF) and `get_fs_type` BPF pass→fail (`backend_select`). Neither had
an exception rewrite, so the exception rule contributed **0 net new BPF
objects and 0 new verifier admissions** in this set. All three real four-vCPU
KVM guest batches exited normally with begin/end markers. Raw coverage,
per-root rewrite logs, compiler failures, and verifier logs:
`results/u-sections-20261003/canonical-ex4/`. The extracted
`copy_from_kernel_nofault` IR also reported four matches under the early pass;
the previous focused KVM run is in `results/u-sections-20261003/ex-focused/`.

Remaining exception-table work includes fault-tolerant stores, multi-entry
forms, register fixups, and other extable types. The canonical image disables
`CONFIG_JUMP_LABEL` and `CONFIG_BUG`; static calls belong to workstream I.

# Typed byte-sized per-CPU store on the matching BusyBox set

The machine import pass now recognizes the exact x86 `movb $1, %gs:$0`
form when its destination resolves to a known per-CPU global. It uses the
same per-CPU address calculation as the existing 64-bit store and emits an
8-bit LLVM store with byte alignment. Other pointer shapes retain their
original assembly. The strict form table marks the two matching
side-effect variants; no verifier or kernel rule changed.

The complete **1,021-function** same-image run used Clang/LLVM 18.1.3,
the Linux 7.1.8 image with SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and two real four-vCPU KVM guest batches. Both guests reached
`F_GUEST_END`. The previous complete set compiled **163** and admitted
**41**; this run also compiled **163** and admitted **41**. Every function
retained its compilation and admission outcome: **0 compiled, 0 verified
delta**.

`__mod_zone_page_state` clears its sole unmapped exact form, then stops at
LLVM BPF instruction selection because other per-CPU and atomic operands
remain unsupported. Its first failure changes from
`unmapped_x86_operation` to `backend_select`. The current importer also
contains the independently committed get-user rule, absent from the prior
full run. It changes `wakeup_preempt`'s first compiler error without
changing its compilation result. The measured admission delta is therefore
the complete current-source result, while the byte-store preflight effect
is localized to `__mod_zone_page_state`.

Raw table, compiler logs, objects, and guest logs:
`results/m2-busybox-byte-write-20261003/full/`. Disposable assembly and
initramfs archives were removed. These are synthetic entry loads, not
composed BusyBox execution or live replacement. Arena compat isolation is
not verification.

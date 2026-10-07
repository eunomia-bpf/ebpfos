# Same-build file callback compile-in (2026-10-02)

The generic package builder now asks U's same-build symbol index for the
unique linked C owner of an external file callback, compiles that unchanged
translation unit through the BPF arch port, and links the callback closure
before method probing. This is enabled for the arch-port frontend. The normal
effect and BPF probes still reject unresolved imports and backend failures.

Both `loop_ctl_fops` and `misc_fops` now produce generated `llseek` packages
from `fs/read_write.c:noop_llseek`: method mask `0x80`, zero effects, zero
unresolved ELF imports. Raw builds and `file-imports.tsv`:
`results/m3-file-import-20261002/{loop-final,misc-final}/`. These are host
package builds; neither package was loaded on the stock verifier.

The live KVM baseline for `/dev/loop-control` returned `ESPIPE` (errno 29)
from `lseek` before route attachment. Its `.open = nonseekable_open` clears
`FMODE_LSEEK`, so the compiled callback cannot be invoked through this FD.
Raw: `results/m3-file-import-20261002/loop-kvm2/guest.log`. The generic batch
classifier now reports `open_disables_seek`; it also recognizes
`replace_fops()` in `misc_open`, which rebinds the live FD away from
`misc_fops`. Raw classifier output: `open-boundaries.tsv`.

As a regression, the unchanged `mem.c` generated package passed stock
verifier load, fault fallback, source takeover and return to native for all
three live char FDs in 4-vCPU KVM:
`results/m3-file-import-20261002/char-kvm2/guest.log`. An earlier run had
guest console output interleaved into the final pass marker; its oracle
returned zero, and the clean rerun passed the harness.

Incremental cost: zero effects, zero arch headers and zero per-driver
implementation. No additional live takeover: the batch remains 6/19.

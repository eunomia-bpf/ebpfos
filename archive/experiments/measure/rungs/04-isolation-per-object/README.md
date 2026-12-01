# 04-isolation with per-object publication

The 04-isolation configuration plus `configs/aot-per-object.config`, which sets
`CONFIG_EBPFOS_AUTOBIND=n`. It is its own configuration because the fragment
changes a compiled decision in the image it measured: per-object pointer units
and the socket binding existed only with AUTOBIND off (`fs/inode.c`,
`fs/dcache.c`, `fs/file_table.c`, `net/socket.c`), while per-task function
views bind only with it on (`kernel/ebpfos/rule_tasks.c:61`). That run's numbers
describe the owner-boundary route alone. Since kernel commit "ebpfos: per-object
publication compiles beside automatic binding" both routes compile in one image,
so a later 04-isolation image holds both and this fragment is a route selector,
not a precondition.

Built in place by the one build path; no candidate stage and no second image
(maintainer, 2026-11-15: one image at any time). Boot log and receipt:
`raw/aot-candidate-boot/candidate-boot.json`, run log
`raw/steps-per-object-20261115/config.log`.

## The `verified` column here

Empty, meaning not measured. The image path takes every definition through the
one trusted load (`runtime/link/image_link.c` forces `BPF_F_TRUSTED_KERNEL`), so
the verifier runs nowhere on this path. The export's `loads.csv` says
`verified` when the plan's entry was `auto`, mapped to VERIFIED, and the trusted
load then succeeded (`runtime/aot/image_export.c:51` reads `entries[i].tier`).
That is a plan word, not a verification. A verify-only run publishes the real
number; VERIFIED owns it.
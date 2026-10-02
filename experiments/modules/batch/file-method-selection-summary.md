# Generic file-method selection (2026-10-02)

The ops package builder now records file callbacks it cannot package in
`unsupported-methods.tsv` and continues with source-defined methods that have
a frame adapter. This avoids an LLVM pass abort on external `noop_llseek` in
`loop_ctl_fops` and `misc_fops`. Both tables remain unpackageable: neither has
another routed method. For `port_fops`, `poll` and `release` lack frame adapters;
its remaining read/write source callbacks reach BPF codegen, where `write`
fails on the `__send_to_port` call. The read closure separately has seven
unbound imports. No new target was admitted or taken over.

The unchanged `drivers/char/mem.c` package still builds with 13 methods,
method mask `0xce`, and seven effect imports. Rebuilt against the boot image's
BTF, it passed the stock verifier and the live `/dev/null`, `/dev/zero`,
`/dev/full` fault, source and native-return phases in 4-vCPU KVM. Raw output:
`results/m3-file-method-select-20261002/char-current-kvm/guest.log`;
build logs and rejected-method manifests are beside it. An initial KVM run
against stale BTF failed before verifier instruction analysis and is retained
at `char-kvm/guest.log`.

Incremental cost: zero effects, zero arch headers, 25 generic Python lines.

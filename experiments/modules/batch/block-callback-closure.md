# Block callback closure behind the pointer frame, 2026-10-02

The generic package builder now retains a recursive LLVM closure,
undefined-symbol list and BPF backend log when a block callback has no
source-compatible pointer frame. It still refuses to build a package: the
current block routes expose scalar request data, whereas unchanged
`submit_bio` and `queue_rq` receive live kernel pointers. The diagnostic is
generated for the block ops type, not by a driver-specific adapter.

Both unchanged-source callbacks were rebuilt from the coherent shared Kbuild
artifacts. `null_queue_rq` has 75 defined and 37 undefined symbols in its
recursive IR closure. Beyond the pointer frame, it needs request lifecycle,
timer, memory, lock and radix-tree semantics; `llc -march=bpf -mcpu=v3`
rejects its wide call and stack arguments, `__multi3`, and variadic printk.
`brd_submit_bio` has 64 defined and 14 undefined symbols; its closure reaches
page allocation, XArray/spinlock and `bio_endio`, and `llc` rejects variadic
printk. These are whole-callback diagnostics: unresolved symbols in
unreachable branches might disappear after valid workload specialization.

The first failure for both packages remains the pointer frame ABI. A scalar
handle cannot be cast to `struct bio *`, `struct blk_mq_hw_ctx *` or
`struct blk_mq_queue_data *`. A later package needs a typed ownership and
effect contract for those live objects before compilation and admission can
establish correctness. No package was emitted or verifier-loaded in this
diagnostic, and no new takeover is claimed.

Raw source, closure, import and backend logs:
`results/m3-block-closure-final-20261002/`. Per-target counts and cost:
`block-callback-closure.tsv`. Incremental cost: zero new effects, zero arch
headers, zero driver implementation lines; only generic package diagnostics
were added. Arena compat, where used elsewhere, supplies isolation rather
than verification.

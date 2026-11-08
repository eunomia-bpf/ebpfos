# Source write authority reaches the loading program

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Combined scalar/pointer write table, fixed-array destinations; libbpf C adapter binds final function owners before load | WK pending; no whole-image gain claimed | Canonical `device_is_bound`: 64/64 separate native matches through the product adapter; existing source-checked insertion expression: 64/64 topology/effects matches |

Raw: `results/u-load-authority-20261011/` (host controls, three focused matrix
replays and one clean-L1 loader guest). Canonical IR/BTF/images were referenced
in place; no full-image compile/load batch ran here. New WK L1 source builds
generate the table automatically; stock and older frozen compiler interfaces
stay recorded. An explicit `--field-authority` table is also supported.

The first producer omits the LRU counter array: five bound rows, rejection at
23 for missing authority at offset 52. An intermediate `inbounds` requirement
still omits it. Fixed-array enumeration without that unnecessary requirement
binds seven rows and restores the strict rejection at 29,
`R1 invalid mem access 'ptr_or_null_'`. It inserts no source NULL/range check.
[Attempt/table extract](load-authority-array-20261011.csv),
[first messages](load-authority-verdicts-20261011.csv),
[final 52 messages](load-authority-final-verdicts-20261011.csv):
12 admit / 38 reject / two unmeasured; no unsafe admission. Canonical LRU,
hlist and tagged rbtree prerequisites remain open; no writer execution claim
is inferred from rejection. [128 paired results](load-authority-differential-20261011.csv).

The actual WK loader admits one existing `task_prio` helper-root control on
the clean committed L1 image: 11 instructions, two global functions, load
only. This tests the standard syscall section (including its sleepable flag),
not a current-task slot compiler binding. The matrix image retains the
private test fixture. [Loader verdict](load-authority-WK-loader-20261011.csv),
[identities](load-authority-identities-20261011.csv).

[Host checks](load-authority-host-controls-20261011.csv): 25 scalar/table,
20 [pointer-origin](load-authority-pointer-controls-20261011.csv), eight binder,
11 adapter and 128 WK checks pass. The no-inbounds table equals the original
table. The [old watcher omitted C edits](load-authority-watcher-20261011.csv);
the repaired watcher includes them. Authority changes invalidate cached loads.
No non-null promotions, phase assumptions, storage substitutions or safety-proof
annotations were added. Annotation count: **0**.

Retained archive: `results/u-load-authority-20261011.tar.gz`, 514 files,
13,724,834 raw bytes / 5,408,912 compressed bytes, every member byte-verified.
[Member and archive hashes](load-authority-retention-20261011.csv).

After `755436002` reached `origin/main`, all 514 archive members were checked
again against that CSV and the loose raw bytes. The loose run and completed
`.build/u-load-authority/` were removed; the compressed archive remains.

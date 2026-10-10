# Published-data retirement continuation

The [retirement CSV](retirement.csv) records its audit time, retirement of published standalone
logs and JSON reports, and the reasons for retaining older raw. The
[inventory](INDEX.md) keeps each run's analysis, extracts and current raw status.

The cleanup previously selected directories and tar archives while leaving
standalone historical reports untouched. It now includes log, JSON and table
formats under the same publication, age and active-use checks. Analyses and
extracts were pushed before retirement. Raw younger than a day, WK-owned
helpers and symlink targets remain protected. Unsupported or malformed output
has an explicit retention reason; the source remains available for diagnosis.

The next run records, in inventory order, cover assembly XOR diagnostics,
mapping retry faults, invalidation completion order and native caller
prototype diagnostics. Their linked CSVs show the recovered commands, failures,
comparisons and measurement scope. They retain the original distinction between
host diagnostics, stock admission and KVM execution. No new compiler or guest
experiment was performed by this lane.

The later newly aged `u-writer-next4-20261009.tar.gz` archive was also retired after its analysis and extract were pushed; its retirement is recorded in the CSV.

This pass prioritized retirement of already-published raw, then new records
and newly aged output. It did not reread old archives to improve extracts.
Reporting code now links the extracts without repeating their row counts or
storage sizes in the analysis prose. Shared freed storage remains in the
inventory; historical evidence gaps remain in the [earlier review](REVIEW.md).

The next continuation published the loop zero-precheck and remote completion records before returning to the oldest extraction hold. Its [corrected restricted-callback analysis](m3-restricted-next-20261001.tar.gz.md) uses the historical writer and consumer to interpret block-completion route inputs. That raw archive was retired only after the corrected analysis, extract and reader lesson were pushed. The retirement CSV also records newly eligible raw retired in the same pass.

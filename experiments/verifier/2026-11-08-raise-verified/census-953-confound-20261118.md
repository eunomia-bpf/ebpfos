# Census 953 carries two changes at once: the word-field rule and a re-lowered corpus

Census 953 (submitted 2026-11-18 09:41 UTC, kernel `eb4b678bc`) is not a
clean measurement of the word-field rule alone. Its `verified-inputs`
prerequisite rebuilds the unit corpus by make rules, because every lowering
stage depends on `inputs/native.vmlinux` and that file moved at 09:39:35 with
the new kernel. The job's own log records it:

```
python3 -m tools.aot.extract_units --jobs 16 --tree … --native …/native.vmlinux
{"units": 31695, "changed": 12368, "removed": 191}
```

So 953 measures **two** changes against census 950:

1. the word-field address rule (`btf_int_word_field`, kernel `eb4b678bc`);
2. 12,368 re-lowered units, which repairs the stale `.str` corpus recorded in
   `stale-str-symbols-20261118.md` (9,810 of 33,461 units held at least one
   `.str` name absent from the image; 9,192 of 950's objects belonged to such
   a unit — 5,136 verified, 3,289 rejected, 595 incomplete, 154 budget, 18
   load_infrastructure).

## Consequence

A raw row delta 953 − 950 cannot be attributed to the mechanism. The corpus
fix alone can move rows: 595 incomplete and 18 `load_infrastructure` rows sat
in stale units, and a corrected lowering can turn an incomplete into a
verdict either way.

## Attribution method, per row

Compare each object's full `diagnostic` between the two censuses, not the
counts:

- 950 diagnostic is `ldimm64 failed to find the address for kernel symbol
  '.str.<stream>.<id>'` and 953 is a verdict → the corpus fix (a preparation
  fact, not a verifier rule).
- both are refusals, diagnostic changed → the mechanism, named by its new
  text.
- neither text mentions `.str` and the row changed verdict → cannot be
  attributed from the text; report it as unexplained rather than as a gain.

`entries.csv` is not usable for this: it has `first_diagnostic` only. Use
each batch's `objects/verifications.json`.

## What this means for the reported number

953's verified count is the honest count of the tree as it stands (one
kernel, one corpus), and that is what the rung reports. The *mechanism's*
gain is the subset above, and is reported separately with its own count. The
two are not added.

Note for the next census: because `verified-inputs` depends on
`native.vmlinux`, **any** kernel change re-lowers the corpus, so a kernel
change can never be measured in isolation by a census. If a clean mechanism
number is wanted, the corpus must be brought current first (a census with no
kernel change), and the mechanism census compared against that one.
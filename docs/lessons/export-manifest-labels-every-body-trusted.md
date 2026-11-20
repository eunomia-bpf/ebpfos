# The export manifest labels every admitted body trusted, so a row built from it has no verified column

2026-11-20. The `02-network` measurement row was published with its `verified` column blank while the
row's own census had verified 18,794 of its 26,867 definitions. The row was honest but incomplete,
and nothing in the row said so: the blank reads as a missing measurement only if you know the
mechanism.

## What happened

`tools/aot/tree.py`'s measurement recipe named the exporter's manifest as the recipe's verdict record:

    verdicts=str(exported/'manifest.json')

That manifest is not a record of verifier verdicts any more. Since the image began loading every body
with `BPF_F_TRUSTED_KERNEL` to obtain its JIT image (2026-11-16), every entry the export writes is
labelled `trusted`:

    inputs/export/manifest.json                        35,362 entries, 35,362 trusted, 0 verified
    inputs/export/batch-000/objects/functions.csv      2,712 rows,     2,712 trusted, 0 verified

`tools/eval/measure.py:213-245 verdict_labels` already documented this in its own docstring -- "The
export manifest labels a body admitted without a verifier verdict `trusted`, so a row built from it
alone shows no `verified` number even when the census verified 22,061 definitions of this image
(2026-11-19)" -- and already accepted a census **directory** as the other record of the same fact,
mapping `verified`->verified and `rejected`/`budget_exceeded`->trusted. The recipe simply never named
one.

## Why the fallback is not optional

Running the row's own procedure over the full inventory, all three ways:

| verdict source | verified | running | trusted | native |
|---|---:|---:|---:|---:|
| manifest only | 0 | 26,866 | 26,866 | 1 |
| census + manifest fallback | 18,794 | 26,866 | 8,072 | 1 |
| census, no fallback | 18,794 | 25,114 | 6,320 | 1,753 |

The third row is the trap inside the fix: a census's loader loses some definitions (1,751
`incomplete`, 2 `load_infrastructure` here), and without `verdict_fallback` those definitions fall
through to `native`, silently converting a missing verdict into "keeps its native body". The fallback
exists for exactly that, so **always pass the manifest as `--verdict-fallback` beside a census**.

## The other half of the number

Number 4 has two halves ("before boot, the compiled definitions it accepts at build time; after boot,
the running subset"). They come from different stages, and the build-time half
(`stages/verification.csv`) reads its own config key, `verification_census`. Fixing only the row's
`verdicts` leaves that stage blank. Correcting a row means all three:

    measure --resume --config <run>/config.json \
      --verdicts <census dir> --verdict-fallback <export manifest> \
      --verification-census <census dir> --live-raw <the attempt's raw>

`--resume` alone does not pick these up: `measurement_main` fills only keys the **saved** config lacks
(`measure.py:1356`), and a published config already has `verdicts`. Patch the run's `config.json`
first, then the flags agree with it. Nothing re-runs: no stage, no guest (23 s for the whole repair).

## Checking a census is this image's census

A census must be the verdict record for *the same linked image*, not a nearby one. `receipt.json` is
no help -- its keys are counts and scope only. Two records do carry identity:

- `progress.json`: `"kernel_image": {"path": ..., "mtime_ns": ..., "size": ...}` -- structured, and
  the right field to compare against the tree's own recorded observation.
- `census-summary.txt`: `# image: inputs/aot.bzImage 5436416 B 20:19:14, aot.vmlinux 141422224 B
  20:19:05` beside `# kernel <sha>`. Prose, but exact.

For the 02-network repair the check was: summary names `aot.vmlinux 141422224 B 20:19:05`, and
`inputs/aot.vmlinux` is 141,422,224 B at 20:19:05 -- same bytes, same pin, and the census's verified
count (18,794) equals what the corrected row then reported. Two independent numbers agreeing.

## What to do at the next rung

The trap repeats for every configuration, because the export path no longer carries verdicts. A census
cannot exist before its image does, so the order is fixed: build and boot (the row publishes with
`verified` blank), run the census of that image, then repair the row by `--resume` as above. Per rung
that is one build job plus a `verified-census` job (job 1616's shape: `make -f tools/aot/tree.mk
RUNG=<rung> verified-census`, ~2 h) plus a 23 s publish. Do not report the row as finished before the
repair, and do not treat a blank `verified` as a zero or as "the verifier accepted nothing".
## 2026-11-20: the same trap on `--verdicts` during a resume (fixed the same day)

`measure --resume` used to merge a supplied `live`/`verdicts`/`verdict_fallback`/
`verification_census` into the saved config **only when the saved config lacked the key**
(`measure.py:1418`, before `6bb7ec84fb`). The 02-network attempt's saved config already had
`verdicts` (the export manifest), so passing `--verdicts <census>` on the resume silently did
nothing and the row stayed blank. Two ways out worked then: patch the saved `config.json` first
(CORE's `c259dfcddd`), or pass `--verification-census`, a key the saved config lacked.

The rule is now split by what the key means. `verdicts` and `verdict_fallback` are statements
about *this publication*, so a supplied record overwrites the saved one; `live` and
`verification_census` are stages/records the boot could not have written, so they keep the
absent-key rule. A bare `--resume` still republishes what the attempt held. The trap to remember
is the one that stays: a boot's own `verdicts` is the export manifest, which labels every body
`trusted` — so a resume that does *not* name a census inherits a blank `verified`, and the fix is
to name the census, not to re-run anything.

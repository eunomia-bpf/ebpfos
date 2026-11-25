# Whole ext4 and virtio-net upstream candidates: obligation counts

Question: for the whole ext4 and virtio-net upstream candidate packages, which
of the ten loader obligations are discharged and which stay open, per image
and per operation?

This is item15's last remaining input. The four case2, sixteen M10 and two
map_create reports were already counted in
[retained-review-20261123](../retained-review-20261123/analysis.md); this file
adds the whole-package cohort and does not rerun or replace them.

## Setup

Inputs are the two existing reports of the same real packages:

- `phobos-2323` — job2323/trial1795437426124078521, source981e878be4, rc0.
  Eight package/state pairs: Native/AOT x publish/unlink for virtio-net and
  ext4, read through the existing standalone `obligations.py`.
- `captured-review-20261123` — host replay1247/trial1795449247137333723 on
  800192799b, rc0, CC/LD/AR0/0/0. It re-reads the four virtio inputs against
  the before/live/rollback inventories USECASE captured in guest jobs2353
  (Native) and2354 (AOT), and so replaces phobos-2323's four virtio rows,
  whose states carried no operation intent. It does not touch ext4.

Kernel basis c6426300d83284b1a41d6fc039ca20944912e017. Entry-map domains are
101 virtio-net and 842 ext4 producer entries. Nothing was compiled, loaded,
linked or unlinked to produce this count; both jobs read retained evidence.

## Results

`report-summary.csv` lists every report with its exact open obligation names;
`version-summary.csv` is the deduplicated cohort, four virtio rows from the
capture and four ext4 rows from2323.

| Package | Image | Operation | Discharged | Open |
|---|---|---|---:|---:|
| virtio-net/upstream-candidate | Native | publish | 0 | 10 |
| virtio-net/upstream-candidate | AOT | publish | 0 | 10 |
| virtio-net/upstream-candidate | Native | unlink | 0 | 10 |
| virtio-net/upstream-candidate | AOT | unlink | 0 | 10 |
| ext4/upstream-candidate | Native | publish | 0 | 10 |
| ext4/upstream-candidate | AOT | publish | 0 | 10 |
| ext4/upstream-candidate | Native | unlink | 0 | 10 |
| ext4/upstream-candidate | AOT | unlink | 0 | 10 |

Cohort total: 8 reports, 80 obligations, 0 discharged, 80 open, 0 refuted.
Every row is `open` because a complete coherent binding snapshot and the
complete inventories are not supplied, not because a rule refused anything.
No count here is an admission decision; the checker refuses nothing.

## What the retained evidence does establish

The captured virtio transactions report 48 text entries plus 48 table-only
publication, six operation maps, 101 candidate programs loaded trusted, and
96/96 publication and restoration with both error counts zero. Five targets
(`__initstub__kmod_virtio_net__981_7295_virtio_net_driver_init6`,
`virtio_net_driver_init`, `virtnet_cpu_dead`, `virtnet_cpu_down_prep`,
`virtnet_cpu_online`) have no resident publication. Program rows run
1/102/49 before/live/rollback, and later ID lookups report 96 present and 5
ENOENT per arm.

These are bounded transaction facts for the resident targets. They are not a
coherent prepare/commit snapshot, an inventory of logical operations and
queued decisions, a census of old-code references, or a shared-layout and
old-state-acceptance record, so no full obligation is discharged by them.
Ext4's 842-entry package does have runtime transactions in a later
delivery, not in the one read here: `experiments/final-real-applications/
ext4-runtime-20261123` records Native2381/2384 and AOT2394/2400 loading all
842 entry programs trusted and publishing/restoring 800 entries plus 36
operation maps with every transaction error zero. Those receipts postdate the
`phobos-2323` states this review read, so they do not change these counts;
they are the transactions a future report should read, and the `availability`
row names the missing current-provider map rather than a failed publication.

## Limits

- Counts are per report, and a report repeats the same package version id in
  both images; `version-summary.csv` keys on package x image x operation.
- Protocol-level subpremises (task-boundary selection, quiescent text
  publication, inverse bindings, provider leases) are recorded separately for
  the retained cohort and are not added to these 80 rows.
- Historical scope is explicit: `scope: global` from each package
  description, with `current_state_validated: false`.

## Conclusion

The whole ext4 and virtio-net upstream candidates discharge 0 of 80
obligations, all open for named missing records. With case2 (10 reports,
8/92), M10 (16 reports, 8/152) and map_create (2 reports, 4/16) this
completes item15's requested real-version population: 36 reports,
20 discharged and 340 open obligations, 0 refuted.
## Reproduction

Re-run 2026-11-25 07:13 UTC from the same config, without rebuilding or
rerunning any producer:

```
python3 -m verifier.tools.componentizer.effects.obligations \
  --config experiments/obligations/loader-side/upstream-20261123/phobos-2323/report/config.json \
  --out /tmp/verify-2323
```

It reports `versions: 8` and the same eight rows, each 0 discharged / 10 open /
0 refuted, so the cohort's counts are reproducible from committed inputs. The
re-run output is a scratch copy; the committed report remains the record.

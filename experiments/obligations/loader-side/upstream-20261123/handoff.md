# Item15: existing upstream packages, standalone reporting

Operator11:51 priority in216040582d: virtio-net first, then ext4. Item19 is
closed with its published counts/open reasons; no further reader polishing
or metadata export for that item is requested.

The concrete inputs here reference the actual producer files.json maps,
not a census or a single representative function. The latest transported
preparation records are virtio-2198 (59 components,101 candidate entries)
and ext4-2241 (692 components,842 candidate entries). USECASE has newer
virtio2286 at the same package path; use the actual existing map and retain
its source metadata. No producer, compiler, image build or package copy.

New receipt delivery41b5373f5e records jobs2294 Native/2295 AOT in
experiments/final-real-applications/virtio-literals-20261123/publications.csv:
101 loaded trusted programs,96 published/restored entries,6 published/
restored operation maps,zero publication/restoration errors on each image.
unpublished.csv identifies the five CPU-hotplug/init entries with no resident
target binding. This is bounded successful publication, not coverage of all
101 declared producer entries. The full per-function tx-1-1.json.gz receipts
named for runs20261123-virtio-literals-native/aot are not in that Git delivery;
export them with the actual producer image.tsv/maps and saved inverse/
binding observations. Preserve actual execution_tier/load flags: trusted101/
verified0. The receipt's per-function verified labels are not code verdicts.

The current binding-state capture has not reached VERIFY. The supplied
state files therefore record only target image/operation and leave unknown
snapshots, inventories and policies absent. They are explicit missing-state
descriptions, not claims of coherent observations. Before publication or
unlink, read the existing target-image records for rules, linked entries,
providers/references, pending journals and restoration. Fill only fields
actually recorded; preserve exact source paths and time/cohort association.
Use separate state files for different subsystem observations when needed.
If those mechanism inventories were not captured, run with these explicit
unknown descriptions and return the exact open reasons; do not invent
snapshot IDs, empty queues, complete inventories or a verified-only policy.

Manual data-only command on phobos, outside every product pipeline:

```
python3 -m verifier.tools.componentizer.effects.obligations --config experiments/obligations/loader-side/upstream-20261123/config.json --out /workspaces/store/trees/edit-loop-native/raw/loader-upstream-20261123
```

Use the same command with --dry-run first. The existing binding_reports
route reads the eight package/state pairs in parallel and writes every
obligation and claim premise. It performs no loads, publications or unlinks;
an open report returns zero and is no refusal. The command builds no reader
binary and invokes no compiler. Existing per-unit callee/type requirements,
write authority, layout/IR and old/new comparison records can be referenced
from the package descriptions directly when retained; absent facts stay
open independently. No new extraction mechanism is requested.

Commit report.json, obligations.csv, results.csv, consumed package.json and
binding-state.json, and the raw producer image.tsv/maps and existing unit/
BTF/binding/journal observations used. For completed matching transactions,
reuse the existing receipts.py retained_review format to record protocol
subpremises; whole-candidate entry counts must match the actual map. The
partial/hanging virtio live attempts are not whole-package success receipts.
Existing preparation counts, symbol binding and runtime publication are
separate facts. Record CC/LD/AR0/0/0 per job and return source/trial paths
through Git. Paper and numbers.tex remain unchanged under operator11:24.

VERIFY's local checkout does not hold these phobos package maps, so only
the JSON/CLI dry-run can be executed there. USECASE runs the actual read at
the package paths, as in the existing workstream arrangement. This host read can
run beside the higher-priority runtime diagnosis; it consumes no guest slot.

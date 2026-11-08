# Switch with an original VMA helper in flight

The existing VMA component now has explicit execution evidence for original
`is_mergeable_anon_vma` as a direct subprogram. Both versions hold a real call
inside that helper while compiled C publishes the group; the old call keeps
its old caller and helper. Separate native Linux matches 64 fork/remap cases,
including complete mapping topology, permissions and retained page contents.

There are still **17 published native entries in eight groups**. One additional
original member is observed running as verified eBPF; it was already in their
source closure. This adds member execution and nested-call switching evidence,
not another native entry or a new WK admission.

[Analysis and CSVs](anon-member-analysis.md) retain the source-call edges,
actual root admissions, explicit releases, true/false result prefixes and
retirement observations. Source layouts remain unchanged.

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-timestamp --context-tool /tmp/rt-random-context-fixed \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-anon-member --context-tool /tmp/rt-random-context-fixed \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_anon_member.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION \
  --out /tmp/NEW-MEMBER-TABLES
```

The [context packager instructions](random-README.md) rebuild its committed
C++ source if the retained executable is unavailable. The C++ observation tool
retains the original member and adds diagnostic entry/return calls before the
normal compiler pipeline. It observes only the left entry's closure, keeping
its writable counters private to that program. The right entry keeps its
unobserved original helper. Final members have static caller context; checked
readers retain their independent contracts. Python orchestrates tools and
reports. Loading, publication, quiescent waiting and inverses remain compiled C.

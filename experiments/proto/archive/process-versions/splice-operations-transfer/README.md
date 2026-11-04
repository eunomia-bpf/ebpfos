# Pipe splice moves and splits stored operations

**Question.** Does a whole-buffer pipe splice transfer a stored binding
without calling `get`, while a partial splice makes another copied binding?

**Setup.** A native KVM client seeds a pipe by anonymous write or file-page
splice, then uses real pipe-to-pipe `splice()` to move the whole buffer,
one byte or half the buffer. Resident old/new tables count method entries
and delegate to Linux's original methods. The client compares editing only
a remaining source buffer with editing every live buffer, closes the source
file, drains and closes the source queue, completes native `synchronize_rcu`,
holds 3 ms, and reads the destination. Two seed kinds, three transfer sizes,
two edits, three seed lengths and two repetitions give 72 cases.

**Result.** All 24 whole-buffer moves empty the source and retain its page,
flags and old table at the destination, without `get` or release during
transfer. All 48 partial moves call `get` once, share the page, clear the
destination merge flag and leave the source remainder. Source-only handling
leaves every destination calling old methods after RCU: 60 confirm and
36 release entries, with old release entry 3.11019–11.18645 ms after grace
completion. Editing both live buffers sends later destination calls to new
methods. Every byte matches: 98,880 returned bytes and 144 EOFs.

**What it teaches.** Reference acquisition/release callbacks alone do not
describe every transfer of a future call target. A whole-buffer move changes
which queue stores the binding without either callback. A split creates a
second binding that a source-only edit does not cover.

**Evidence.** [Analysis](analysis.md), [key data](measurements.csv),
[transfer lesson](../../../../../archive/lessons/px1-splice-operations-transfer.md) and
[updated build-warning lesson](../../../../../archive/lessons/kbuild-misleading-switch-break.md).
Raw: `results/px1-splice-operations-transfer-20261010a/` (failed client build,
three compressed files, 3,708 bytes) and
`results/px1-splice-operations-transfer-20261010b/` (72-case KVM run, five
compressed files, 51,751 bytes), both retained. The adjacent CSV has 77
records, 79,418 bytes, including the build failure and one console insertion.
The second build, first guest execution and first extraction passed.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/process-versions/splice-operations-transfer \
  --out results/px1-splice-operations-transfer-new-run
python3 experiments/proto/archive/process-versions/splice-operations-transfer/extract.py \
  --run results/px1-splice-operations-transfer-new-run \
  --out experiments/proto/archive/process-versions/splice-operations-transfer/new-measurements.csv
```

The runner reads the existing image in place. The optional `--failed-run`
extracts the retained original build failure; fresh reproduction need not
have one. The parser rejoins only the one exact observed insertion. Table
edits are sequential without concurrent pipe users, and all code remains
resident. No compiled eBPF switch, migration, old-code unloading or
whole-image batch is demonstrated.

Next question: after a whole-buffer move preserves `CAN_MERGE`, can a later
destination write extend that moved page, including when a `tee` alias exists?

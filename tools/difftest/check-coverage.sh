#!/bin/sh
# SPDX-License-Identifier: MIT
# check-coverage.sh - every passing generated package must have a differential.
#
# The batch runner (experiments/modules/batch/run.py) admits a generated
# package to `takeover=pass` only when its *source* has a live takeover KVM
# fixture (FIXTURES).  A "passing generated package" is therefore a source
# here whose module or single file-class candidate compiles, loads and takes
# over.  This script lists every such row across all batch coverage tables
# under results/, collapses them to the fixture sources, and asserts each is
# present in packages.tsv with a verdict-bearing differential log.
#
# Exits 0 and prints DIFTTEST_COVERAGE_PASS, or 1 with the uncovered set.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
manifest="$here/packages.tsv"
test -r "$manifest"

python3 - "$root" "$manifest" <<'PY'
import csv, glob, os, re, subprocess, sys
root, manifest = sys.argv[1], sys.argv[2]

# The differential evidence is a claim about the committed kernel: a run
# proves something about the gitlink the manifest points at.  If the gitlink
# moves without a re-verification, every evidence dir silently describes an
# older kernel while the gate stays green, so resolve the current gitlink and
# bind the guest kernel identity each evidence console records to it.
kernel_rev = subprocess.run(
    ["git", "-C", root, "rev-parse", "HEAD:kernel"],
    capture_output=True, text=True).stdout.strip()
if not kernel_rev:
    # Without the gitlink the binding below would be a silent no-op (every
    # `kernel_rev.startswith(...)` skipped), letting stale evidence pass, so
    # treat an unresolvable gitlink as a hard failure.
    raise SystemExit("DIFTTEST_COVERAGE_FAIL cannot resolve HEAD:kernel")

# Sources the batch runner can reach takeover=pass for (FIXTURES in run.py:
# char/mem.c, net/dummy.c, net/veth.c).  Deriving them from FIXTURES would
# reimplement run.py's source_of() against the kernel tree; OFF_ADMITTED below
# instead enforces this mirror is closed.
ADMITTED = {"drivers/char/mem.c", "drivers/net/dummy.c", "drivers/net/veth.c"}
# Source-derived takeovers (unmodified source, zero new effects) — these have a
# full-pass row in the committed table but are not generated packages, so they
# need no differential (see docs/implementation.md).
SOURCE_DERIVED = {"drivers/block/null_blk/main.c"}

CANONICAL = os.path.join(root, "experiments", "modules", "batch", "coverage.tsv")
tables = [CANONICAL]
tables += sorted(glob.glob(os.path.join(root, "results", "**", "*.tsv"),
                           recursive=True))
rows = []
canonical = []  # (key, path) full-pass rows in the committed canonical table
canonical_candidates = {}  # (source, kind) -> {candidate cells seen}
off_admitted = []
skipped = 0
for path in tables:
    try:
        table = list(csv.DictReader(open(path), delimiter="\t"))
    except OSError:
        continue
    # The batch runner has named the compile column both `package_compile`
    # (current) and `compile` (earlier runs); older `*.tsv` hold real full-pass
    # claims, so accept either rather than skipping them.  A table keyed like a
    # coverage table that has neither column has been renamed out from under
    # this scan, so count it instead of letting the claim silently shrink.
    headers = set(table[0]) if table else set()
    col = ("package_compile" if "package_compile" in headers
           else "compile" if "compile" in headers else None)
    if col is None:
        # A coverage table's other two status columns are `load`/`takeover`
        # (run.py FIELDS).  A table that kept `source`+`load`+`takeover` but
        # lost or renamed its compile column is coverage-shaped and must not
        # vanish, so count it as skipped; identity-only tables (e.g. a
        # planner discovery.tsv with `source`+`kind`) do not match.
        if "source" in headers and {"load", "takeover"} <= headers:
            skipped += 1
        continue
    for r in table:
        if all(r.get(k) == "pass" for k in (col, "load", "takeover")):
            src, kind = r.get("source"), r.get("kind")
            if src in SOURCE_DERIVED:
                continue
            key = (src, kind) if kind == "module" else (src, "file_class")
            if src not in ADMITTED:
                # A full-pass row outside the mirrored fixture set: never
                # silently drop the claim for it.
                off_admitted.append((key, os.path.relpath(path, root)))
            if path == CANONICAL:
                canonical.append(key)
                canonical_candidates.setdefault(key, set()).add(
                    (r.get("candidate") or "").strip())
            rows.append((key, os.path.relpath(path, root)))

# The canonical table is produced by run.py, so its writer's field names are
# the source of truth.  A rename there must fail here, not silently empty the
# scan above.  FIELDS spans several lines, so accumulate the tuple.
run_py = os.path.join(root, "experiments", "modules", "batch", "run.py")
fields, acc = [], None
for line in open(run_py, encoding="utf-8"):
    if acc is None:
        if line.startswith("FIELDS = ("):
            acc = line
    else:
        acc += line
    if acc is not None and ")" in acc:
        fields = re.findall(r'"([^"]+)"', acc)
        break
need = {"package_compile", "load", "takeover", "source", "kind"}
field_drift = sorted(need - set(fields)) if fields else sorted(need)

required = ("source", "candidate", "kind", "route", "package_mask",
            "difftest_kind", "driver", "evidence", "seeds", "fixture")
covered = {}
manifest_dupes, manifest_wrong_kind = [], []
with open(manifest, encoding="utf-8") as fh:
    rd = csv.DictReader(fh, delimiter="\t")
    manifest_missing = sorted(set(required) - set(rd.fieldnames or []))
    for r in rd:
        src = r.get("source")
        if src in covered:
            manifest_dupes.append(src)
        covered[src] = r
        # The route decides which mask evidence is required; keep it to the
        # two routes the guard knows how to bind.
        if r.get("route") not in ("net_device_ops", "file_operations"):
            manifest_wrong_kind.append((src, r.get("route")))
# The differential's subject must still exist: a renamed source leaves the row
# (and any stale coverage table naming it) standing as a claim about nothing.
# Sources are kernel-tree-relative (run.py reads ROOT/kernel/<source>); accept
# a top-level path too, for a source outside the submodule.
def _exists(src):
    return (os.path.isfile(os.path.join(root, "kernel", src))
            or os.path.isfile(os.path.join(root, src)))
manifest_src_missing = sorted(
    src for src in covered if src and not _exists(src))
# A present-but-empty cell (e.g. no `candidate`) satisfies the presence check
# while naming nothing; every required cell must carry a value.
manifest_empty = sorted(
    (r.get("source") or "<no source>", col)
    for r in covered.values() for col in required
    if not (r.get(col) or "").strip())

# The `candidate` cell names the batch-run planner candidate(s) whose package
# the differential exercised.  Bind it to the committed table's full-pass rows
# for the same source, comparing the `+`-joined name set with the harness-
# emitted tokens (module candidates are the source path; file_class candidates
# are `<source>:<method>`) reduced to the trailing method, so a relabeled or
# emptied candidate is caught instead of standing as an unbound claim.
def _leaf(name):
    return name.rsplit(":", 1)[-1]


manifest_candidate_unbound = []
for src, r in covered.items():
    kind = r.get("kind")
    key = (src, kind) if kind == "module" else (src, "file_class")
    srcs = canonical_candidates.get(key)
    # No full-pass canonical row -> the differential covered nothing; the
    # coverage section below reports that key separately.
    if not srcs:
        continue
    allowed = {_leaf(s) for cell in srcs for s in cell.split("+")}
    named = {_leaf(c) for c in
             (r.get("candidate") or "").split("+") if c}
    if named and named != allowed:
        manifest_candidate_unbound.append(
            (src, (r.get("candidate") or "").strip(), sorted(allowed)))

# A malformed manifest must fail before anything reads a column by name, so
# the report names the defect instead of dying in a KeyError.
if manifest_missing or manifest_dupes or manifest_wrong_kind \
        or manifest_src_missing or manifest_empty \
        or manifest_candidate_unbound:
    if manifest_missing:
        print(f"  MANIFEST_COLUMNS missing {manifest_missing}")
    for src, route in manifest_wrong_kind:
        print(f"  MANIFEST_ROUTE {src}: unknown route {route!r} "
              f"(no mask evidence can be bound)")
    for src in manifest_dupes:
        print(f"  MANIFEST_DUPLICATE {src}: repeated row (later silently wins)")
    for src, cand, allowed in manifest_candidate_unbound:
        print(f"  MANIFEST_CANDIDATE {src}: candidate {cand!r} "
              f"names no full-pass canonical row (allowed {allowed})")
    for src in manifest_src_missing:
        print(f"  MANIFEST_SOURCE {src}: manifest source does not exist")
    for src, col in manifest_empty:
        print(f"  MANIFEST_EMPTY {src}: empty {col} column")
    raise SystemExit(1)

# The admitted-fixture set above mirrors run.py's FIXTURES.  Assert the
# manifest covers every non-source-derived fixture name, so a new fixture
# cannot be admitted without a differential row (drift that would otherwise
# silently un-cover it).
fixture_names = set()
run_py = os.path.join(root, "experiments", "modules", "batch", "run.py")
for line in open(run_py, encoding="utf-8"):
    m = re.search(r'\{"name":\s*"([^"]+)"', line)
    if m:
        fixture_names.add(m.group(1))
# A reformatted fixture dict would match nothing and empty the set, silently
# disabling the coverage check below; fail loudly instead.
fixture_parse = not fixture_names
# null_blk's `takeover=pass` is source-derived; it is not a generated package.
SOURCE_DERIVED_FIXTURES = {"null_blk"}
manifest_fixtures = {r["fixture"] for r in covered.values()}
fixture_drift = sorted(fixture_names - SOURCE_DERIVED_FIXTURES - manifest_fixtures)

uncovered = sorted({key for key, _ in rows if key[0] not in covered})
# The manifest's kind is a claim, not something a reader should trust: a row
# mislabelled `file_class` for a full-pass `module` (or vice versa) would pass
# every other check while pointing the mask binding at the wrong evidence
# shape.  Bind it to the kind the batch run actually observed.
observed_kind = {src: kind for (src, kind), _ in rows}
kind_bad = sorted((src, r["kind"], observed_kind[src])
                  for src, r in covered.items()
                  if src in observed_kind and observed_kind[src] != r["kind"])
missing = []
mask_fail = []
for src, r in covered.items():
    for ev in r["evidence"].split(";"):
        log = os.path.join(root, ev, "difftest", "console.log")
        if not os.path.isfile(log):
            missing.append((src, ev, "no log"))
            continue
        text = open(log, encoding="utf-8", errors="replace").read()
        # The guest prints its RC exactly once during the authoritative run;
        # require exactly one zero-RC line, so a replayed/concatenated log
        # (an earlier passing seed plus a later failing run) cannot satisfy
        # the check with a stale earlier line.
        rcs = re.findall(r"GUEST_LINUX_RC=(\d+)(?![0-9])", text)
        if rcs != ["0"]:
            missing.append((src, ev, f"GUEST_LINUX_RC != single 0 ({rcs})"))
            continue
        # The guest log does not name the adapter, so require the persisted
        # host verdict to record the differential actually ran against the
        # component (a native-vs-native replay would otherwise pass).
        verdict = os.path.join(root, ev, "difftest", "verdict.txt")
        vtext = (open(verdict, encoding="utf-8", errors="replace").read()
                 if os.path.isfile(verdict) else "")
        if "vs component(guest)" not in vtext:
            missing.append((src, ev, "no 'vs component(guest)' host verdict"))
            continue
        # The verdict must name this row's kind and its own evidence dir, so a
        # verdict cannot stand in for a differently-kinded or copied run.
        if not re.search(rf"DIFTTEST_KVM_PASS {re.escape(r['difftest_kind'])} ",
                         vtext):
            missing.append((src, ev, f"verdict kind != {r['difftest_kind']}"))
            continue
        if not re.search(rf"out={re.escape(os.path.join(root, ev, 'difftest'))}"
                         r"(?=\s|$)", vtext):
            missing.append((src, ev, "verdict out != evidence dir"))
            continue
        # net_device_ops evidence carries the observed effect mask and fault
        # count (M3_NET_STATS); bind them to the manifest claim.
        if r["route"] == "net_device_ops":
            stats = re.findall(r"M3_NET_STATS[^<\n]*", text)
            # An empty/garbage claim would make `mask=` match any stats line.
            if not re.fullmatch(r"0x[0-9a-fA-F]+", r["package_mask"]):
                mask_fail.append((src, ev,
                                  f"bad mask claim {r['package_mask']!r}"))
            elif not stats:
                mask_fail.append((src, ev, "no M3_NET_STATS line"))
            else:
                want = re.compile(rf"mask={re.escape(r['package_mask'])}"
                                  r"(?![0-9a-fA-F])")
                lines = [s for s in stats if want.search(s)]
                if not lines:
                    mask_fail.append((src, ev, f"mask != {r['package_mask']}"))
                # Every stats line at this mask must show a full dispatch;
                # first-match would let a later fallback batch escape.
                for line in lines:
                    lm = re.search(r"linux=(\d+)", line)
                    cm = re.search(r"component=(\d+)", line)
                    if not lm or not cm or lm.group(1) != "0" \
                            or cm.group(1) == "0":
                        mask_fail.append((src, ev,
                                          f"not a full component dispatch "
                                          f"({line.strip()})"))
                    if not re.search(r"faults=0(?![0-9])", line):
                        mask_fail.append((src, ev, "faults != 0"))
        else:
            # Non-net routes (char fops) record the mask they loaded in a
            # marker file; bind it so the manifest claim is not unverified.
            mpath = os.path.join(root, ev, "difftest.mask")
            mtext = (open(mpath, encoding="utf-8", errors="replace").read()
                     if os.path.isfile(mpath) else "")
            mm = re.search(r"M3_PACKAGE_MASK (\S+)", mtext)
            if not mm:
                mask_fail.append((src, ev, "no M3_PACKAGE_MASK marker"))
            elif mm.group(1) != r["package_mask"]:
                mask_fail.append((src, ev,
                                  f"mask {mm.group(1)} != {r['package_mask']}"))
            # The fops route counts native fallbacks (M3_FOPS_STATS); since
            # the char trace is within the component size cap, the component
            # must have dispatched every op, so the count must be zero.  A
            # merely-loaded package would still record the mask.
            if r["route"] == "file_operations":
                # Every char op is within the component size cap, so the
                # component must have dispatched all of them: linux=0 on
                # every M3_FOPS_STATS line (a single later native fallback
                # would escape a first-match check).  A merely-loaded
                # package would still record the mask.
                fstats = re.findall(r"M3_FOPS_STATS linux=(\d+)", text)
                if not fstats:
                    mask_fail.append((src, ev, "no M3_FOPS_STATS line"))
                for linux in fstats:
                    if linux != "0":
                        mask_fail.append((src, ev,
                                          f"component did not dispatch "
                                          f"(linux={linux})"))
        # The `seeds` claim (the documented seed set the evidence is bound
        # to) is otherwise unbound: the gate up to here checks kind/mask/out/
        # RC, none of which distinguishes two runs of the same seed.  Bind
        # this dir's trace header to the set, so a documented three-seed
        # binding cannot be satisfied by three same-seed re-runs.
        seeds = [s for s in (r.get("seeds") or "").split(",") if s]
        tr = os.path.join(root, ev, "difftest", "trace.txt")
        tm = re.search(r"^# difftest \S+ trace v1 seed=(\d+) ",
                       open(tr, encoding="utf-8", errors="replace").read()
                       if os.path.isfile(tr) else "")
        if tm is None:
            missing.append((src, ev, "no trace.txt seed header"))
        elif tm.group(1) not in seeds:
            missing.append((src, ev,
                            f"trace seed {tm.group(1)} not in manifest seeds "
                            f"{seeds!r}"))
    # ...and the converse: every declared seed needs an evidence dir, or a
    # row could claim three seeds while pointing at two dirs and still pass.
    # The same pass also binds each dir's kernel identity: the guest console
    # records `Linux version <uts>-g<hash>` with the build's git hash, so the
    # run must have booted the kernel the manifest claims.  A stale dir (from
    # before a gitlink move) fails here instead of passing silently; a kernel
    # built without the commit in its git tree (localversion absent) records
    # no hash and also fails.
    seen = set()
    for ev in r["evidence"].split(";"):
        p = os.path.join(root, ev, "difftest", "trace.txt")
        if os.path.isfile(p):
            m = re.search(r"^# difftest \S+ trace v1 seed=(\d+) ",
                          open(p, encoding="utf-8", errors="replace").read())
            if m:
                seen.add(m.group(1))
        clog = os.path.join(root, ev, "difftest", "console.log")
        ctext = (open(clog, encoding="utf-8", errors="replace").read()
                 if os.path.isfile(clog) else "")
        km = re.search(r"Linux version \S+-g([0-9a-f]{12,})\b", ctext)
        if km is None or not kernel_rev.startswith(km.group(1)):
            missing.append((src, ev,
                            f"kernel identity {km.group(1) if km else None} "
                            f"!= gitlink {kernel_rev[:12]}"))
    for s in seeds:
        if s not in seen:
            missing.append((src, r["evidence"],
                            f"declared seed {s} has no evidence dir"))

# A manifest row whose source no longer reaches full-pass anywhere (e.g. a
# generation/route regression) would otherwise stand as a stale claim.
observed = {k[0] for k, _ in rows}
stale = sorted(src for src in covered if src not in observed)
# The canonical table is the claim of record; a partial run.py regeneration
# rewrites it with the statuses it reached.  Historical tables under results/
# would otherwise keep the manifest satisfied while the canonical claim
# silently weakened, so require the canonical table itself to carry each
# admitted source.
canonical_srcs = {s for s, _ in canonical}
canonical_weak = sorted(src for src in ADMITTED if src not in canonical_srcs)

print(f"passing generated candidates (takeover=pass): {len(rows)}")
print(f"manifest rows: {len(covered)}  run.py fixtures: {len(fixture_names)}"
      f"  coverage tables skipped: {skipped}")
if field_drift:
    for f in field_drift:
        print(f"  FIELDS_DRIFT run.py FIELDS lost status column '{f}'")
if skipped:
    print(f"  SKIPPED_TABLES {skipped} coverage-shaped table(s) lacked "
          f"'package_compile'")
if off_admitted:
    for src, kind in sorted({k for k, _ in off_admitted}):
        print(f"  OFF_ADMITTED {src} ({kind}): full-pass row not in the "
              f"mirrored fixture set")
if uncovered:
    for src, kind in uncovered:
        print(f"  UNCOVERED {src} ({kind})")
for src in stale:
    print(f"  STALE {src}: manifest row, but no full-pass row corroborates it")
for src in canonical_weak:
    print(f"  CANONICAL_WEAK {src}: no full-pass row in the committed "
          f"coverage.tsv (only a historical results/ table corroborates it)")
for src, claim, obs in kind_bad:
    print(f"  KIND_MISMATCH {src}: manifest says {claim}, run observed {obs}")
if missing:
    for src, ev, why in missing:
        print(f"  NO_EVIDENCE {src}: {ev}/difftest/console.log ({why})")
if mask_fail:
    for src, ev, why in mask_fail:
        print(f"  MASK_MISMATCH {src}: {ev}/difftest/console.log ({why})")
if fixture_parse:
    print("  FIXTURE_PARSE no {\"name\": ...} in run.py FIXTURES (format drift)")
if fixture_drift:
    for name in fixture_drift:
        print(f"  FIXTURE_UNCOVERED {name}: run.py admits it, manifest has no row")
if off_admitted or uncovered or stale or missing or mask_fail or fixture_drift \
        or field_drift or skipped or kind_bad or canonical_weak or fixture_parse:
    raise SystemExit(1)
print("DIFTTEST_COVERAGE_PASS")

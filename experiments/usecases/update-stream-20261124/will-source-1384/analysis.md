# Baseline-preserving source proposals and first lowering (RQ2)

The frozen image remains c6426300d8. The single currently materialized source
checkout is a8b5e8dcc95f; the projection records that distinction. This is a
host producer result, not an exact image-source identity assertion, verifier
admission, complete dependency closure, or live update result.

Job1380 applies retained upstream patches forward with zero fuzz to flat
changed-file proposal artifacts, preserving the baseline backports and its
busy-poll repair. The kernel checkout is untouched. Of26 stream rows,
14 are new runtime candidates,7 already backported and5 test/comment rows.
13 runtime patches project,11 form complete prefixes. Stage18,
cf3c71eed0b7 (ext4_fc_submit_bh to bh_submit), fails its first context hunk
at184; the second dry-run hunk matches at688 with offset29. The two later
runtime projections retain this unresolved predecessor explicitly. A patch
context result is neither a compiler nor a safety verdict.

| Stage1 producer attempt | Result |
|---|---|
|1382, two C frontends|Both fail: lexical header overlay misses canonical kernel symlink; icount_read_once undeclared. Result collection also lacks global units/compilation.json.|
|1384, same persistent output after correction|105/105 selected functions compiled,0 missing required lowered.bc files. No guest or normal verifier load.|

Stage1 changes the inode-refcount helper contract across14 paths. The restored
image configuration supplies two affected translation units: fs/inode.c
(92 functions) and fs/ext4/ialloc.c (13). The remaining changed paths are
retained in the source/header overlay; this is not a claim to have compiled
all upstream callers. Actual required imports, shared contracts and the
whole publication set remain to be evaluated.

The shared Source producer now retains lexical and canonical names for the
same header overlay and reads the existing source-providers.json bindings
when selectively restored units have no global compilation.json. All31692
retained baseline bindings remain available; no missing proposed body is
substituted with an old body. Candidate lowering uses the existing producer.
The old failure records are zipped before the same output is reused.

Image/kernel/Native CC/LD/AR are0/0/0 throughout. Component C frontend
invocations are separately4:2 failed and2 successful. The focused existing
host test1378 initially fails because a fixture name shadows unittest.mock;
1379,1381 and1383 pass after the fixture and actual symlink/header/index
regressions are covered. No additional pytest node or full suite is added.

results.csv and projections.json preserve all26 proposal outcomes;
producer-functions.csv preserves all105 functions and actual output sizes.
projection-and-producer-records.zip contains the changed-file proposals,
patch attempts, header overlays, selected mappings and old/new producer
records. Raw bitcode/objects remain in the one persistent tree recorded in
those mappings. Next: package the complete first-stage closure through the
existing producer and evaluate actual ordinary loads and composition gaps;
retain the fast-commit layout/provider/callback-ABI requirements explicitly.

The single source checkout differs from image c642 only in eight BPF/tool
paths according to git diff --stat c6426300d8 HEAD. All30 changed stream
source/header paths are outside that list; the two HEAD identities remain
separate in the records. This does not equate the whole source configurations.

Original-holder discovery1387/trial1795533096424818693 reuses the existing
root-limited subsystem_catalog reader for fs/inode.c and fs/ext4/ialloc.c,
with all3 original IR modules and its Native/inline inputs present. It is
queued in heavy after the current AOT census; no full1.4GB compressed catalog
is materialized in Python. The actual holder set and any additional unit
requests will come from that reader's result.

The next runtime stream stage is order4,3fb803cdfbb1 (Use %pe to print
PTR_ERR()). Its cumulative five configured translation units contain326
selected functions. CLI dry-run0 precedes producer1388; its actual outcome
is pending. No stock-verifier or online acceptance count is asserted.

Stage18's first hunk spans the include/cache declarations and the callback
signature. Earlier snapshot stages add ext4_fc_range_cachep, limit macros
and ext4_fc_set_snap_err between that context and the unchanged callback
signature. This explains the exact-context mismatch; a reconciled complete
patch is still required. The changed bio callback ABI and bh_submit provider
requirements remain separate composition obligations even after that source
reconciliation. The untouched first conflict and failed dry-run stay retained.

# Stricter checker with the native source frontier

P's source-frontier archive now includes the approved `215e4ffe8` checker.
Two real KVM controls at four CPUs / 4,096 MiB pass: the registration-only
boot reports **1,563 IDs, return 0**; a separate load-only guest admits the
valid nullable-pointer caller and rejects the invalid scalar caller with
`rc=-22`. No control entry executes, and no BusyBox function count is claimed.

Actual image SHA256 `a73b8f5c94b9819d3da3e0698602fac1a2858e66584306434685fed5c43e40c6`, BTF/ELF
`031d35a338a9bc5b39c02c1b595fb042e531a0b1cd477d63cf04f7550c21a878`. Configuration delta is `{}`; verifier limits stay
fixed. The checker object is borrowed unchanged from the verified `092314Z`
build; the verifier object is not recompiled. Registration objects are rebuilt. Linux's normal registration/resolver,
link, BTF and boot tools complete 23 successful commands. The source
frontier retains P's 10 new usable bindings and earlier ABI recoveries;
V's separate value-record exports have not been merged into this archive.
Canonical IR/BTF/images are reused in place.

Current scoped `093522Z` and the old whole-image checkpoint keep their
selected inputs. Their admission and closure remain pending. This image is
eligible for the following scoped handoff only; results are compared by named
functions, without isolated attribution across changed inputs. The control
script's command-count label was corrected while it was waiting, before any
guest started; the prior script remains compressed.

Raw: `results/wk-native-frontier-checker-20261014T100918Z/` contains `launch.json.gz`,
`image/native-link-commands.json.gz`, both serial transcripts/output archives,
positive/negative loader triplets and `control-result.json.gz`.
[Key data](wk-native-frontier-checker-20261014T100918Z.csv). The invalid verifier diagnostic explicitly requires
a pointer or NULL; it grants no scalar pointer or authority. The two newest
WK typed-store builds remain, including the one used by the active scope.

The next scope is now queued at compiler `53fbc6b67`, including V's prototype
preservation, SC's latest caller-write guards and U's source memory-store
binding fix, on this image and P's source-frontier definition. It waits for
`093522Z`'s audited result and exact pushed analysis/CSV; no new scope or KVM
batch has launched. The earlier unlaunched `e666c2721` queue was stopped while
its predecessor remained unfinished. Its committed plan remains historical.
The generated metadata has 1563 entries,
1607 source mappings and 69 contracts;
it emits no function body. `next-scope-plan.json.gz` and `queue.json.gz`
retain the actual input readback and process. Current scope and whole-image
checkpoint keep their original inputs.

Retired 10 inactive generated build intermediates, reclaiming
1,222,201,344 allocated bytes. Seven older
WK preparation bitcode files belonged to already-pushed analyses/extracts;
three new kernel link/compression intermediates were rebuildable and retired
only after this image passed KVM controls. Actual image/BTF, thin-archive
members and both typed-store trees remain. No raw evidence or canonical asset
was deleted. Workspace use 87.36% → 86.45% at readback.
[Retired paths/bytes](wk-native-frontier-checker-20261014T100918Z-retirement.csv); `build-retirement.json.gz` retains the
publication readback and no-active-use check.

The launch description initially called this “no new kernel object compilation”; the actual command record compiles both registration objects. The corrected report distinguishes those objects from the reused verifier; the original launch description remains compressed.

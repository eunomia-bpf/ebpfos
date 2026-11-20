# The 70 tools.csv rows marked "remaining in final image": which removals fall to the native fallback

CORE, 2026-11-20. Task (coordinator 09:51, item 2): "delete each whose removal leaves the construct to the existing
whole-function native fallback ... with the focused unit test it touches and no image build; leave the rows that
would need a new lowering, and say which they are."

Basis: every row read **at its recorded revision** `51a54a96bb` (all 70 rows carry that `source_revision`), not at
HEAD, because both lines and bodies have moved since. The rule applied is AGENTS.md's: "a function the backend or
the JIT cannot emit stays native as a whole, in place, called across the native boundary and counted in the declared
native set".

The single question per row is: **when the check is gone, what receives the construct?**
- If it falls into the **whole-function native fallback**, the row is deletable.
- If it instead falls into another *new* mechanism (a migration epoch, a BPF conversion callback, a path that would
  need code that does not exist), it is not a fallback and the row must stay.

---

## Group A — `tools/componentizer/migrate/` (44 rows): NOT deletable, no native fallback exists here

All 44 are `throw std::runtime_error(...)`/`return false` inside the six layout-migration tools
(`append_layout.cpp`, `value_relayout.cpp`, `field_records.h`, `object_roots.h`, `object_fields.cpp`,
`pointer_core.h`, `core_fields.cpp`, `static_roots.cpp`).

**What actually receives a construct when one throws:** not native. The only caller is
`ComponentVersion.prepare_layout_update` (`runtime/link/component_version.py:165`) → `prepare`
(`runtime/link/layout_update.py`). Its failure handling tries the next strategy in a fixed order:

1. `object-fields` — owner-slot lowering, in place;
2. `core-fields` (CO-RE relocations) and `side-fields` (added-field split);
3. if neither is complete, `requires_epoch` is set and `build_owned_epoch` emits a **BPF conversion callback**
   (`link_migration.cpp`), which the verifier then adjudicates like any other body.

So a removed check produces `strategy='epoch'` — a **BPF program built by a migration compiler**, not the native
fallback. Deleting these would not "leave the construct to the native fallback"; it would make the epoch path the
silent default for layout changes the compiler cannot express, which is a new lowering policy, not a fallback.

Evidence, per file, that the row is a tool-level inapplicability rather than a tier decision
(`git show 51a54a96bb:<file>`):

| file | rows | representative text at 51a54a96bb |
|---|---:|---|
| `append_layout.cpp` | 8 | `throw std::runtime_error("escaping or interpreted pointer requires another relayout policy")` (l.80-83); `"unresolved source field address"`; `"source access crosses a field or object boundary"`; `"missing retained field"`; `"by-value signature requires relayout"`; `"unsupported owned return or argument signature"`; `"embedded argument user requires relayout"`; `"owned global/container requires allocation relayout"` |
| `value_relayout.cpp` | 7 | same family for owned locals/returns: `"by-value signature requires allocation relayout"`, `"owned return is unsupported"`, `"local requires allocation relayout"`, `"global producer requires another relayout policy"` |
| `field_records.h` | 6 | `"incomplete source record"`, `"field relocation needs named complete byte-aligned members"`, `"source field has no exact IR cell"`, `"dynamic object reference needs another side-storage policy"`, `"escaping root or non-memory field user"`, `"access is not one complete scalar or pointer field"` |
| `object_roots.h` | 7 | `"missing complete source record"`, `"cached record has no complete source IR shape"`, `"cached pointer needs its complete source variable type"`, `"owner data field is absent"`, `"opaque field relocation needs matching source pointer ABIs"`, `"opaque additions need a side-field initialization/lifetime policy"`, `"opaque field representation requires migration"` |
| `object_fields.cpp` | 2 | `"original owner function has no data-slot load"`, `"retained field representation changed"` |
| `pointer_core.h` | 4 | `"record argument has no complete source IR shape"`, `"record argument field has no source index"`, `"added or removed argument fields require another layout policy"`, `"changed argument field representation requires migration"` |
| `core_fields.cpp` | 2 | `"field has no source member index"`, `"changed field representation requires migration"` |
| `static_roots.cpp` | 8 | `"missing nonnegative geometry"`, `"missing source identity"`, `"missing function-static source identity"`, `"fragmented original static storage"`, `"source storage geometry required"`, `"unknown source record"`, `"complete source geometry required"`, `"population geometry overflow"`. Note the distinction inside this file: geometry that *fails a test* is recorded as an **obligation** and the tool continues; only a *malformed input* throws. |

**A stronger reason than "the epoch comes next", verified by reading the code:** in most of these rows the
statement after the check dereferences the very thing the check established, so deleting the check is a **null or
out-of-range dereference, not a fallback**. Four examples, each read at `51a54a96bb`:

- `object_roots.h:14-15` -- `if(!result) throw ...; return result;`. Delete the line and the function returns null.
- `object_roots.h:74` -- `if(found==fields.end()) throw`; the next line begins `for(auto &instruction:...)` on the
  record `found` was looked up in, and later uses `found->second`.
- `pointer_core.h:127-128` and `:137` -- `if(!shape) throw ...; return shape;` and a function whose only statement
  is the throw, so its caller gets garbage.
- `field_records.h:87-88` -- `if(index==type->getNumElements()) throw`; the next line indexes
  `type->getElementType(index)` with that same out-of-range `index`.
- `value_relayout.cpp:86-87` -- `throw` where `formals`/`roots` were not filled; the next line pushes
  `plan.records.at(found->second)` with `found` possibly `end()`.
- `append_layout.cpp:95-100` -- `if(!field) throw`; then `field->name` and `field->bits` on the next lines.

So for these rows the "construct" is not a function body at all: it is a **layout-migration tool's own input
precondition**, and removing the check turns a reported inapplicability into a crash in the compiler tool. The native
fallback is not reachable from here, because nothing in this family chooses an execution tier (`migrate/README.md`:
"This analysis neither selects an execution tier nor refuses function compilation").

**A further fact that decides the group on its own:** `prepare_layout_update` has **no caller anywhere in the
repository** (`grep -rn prepare_layout_update` finds only its definition, its docstring in `component_version.md`
and `migrate/README.md`). These 44 refusals are on a path nothing in the image build or the measurement runs today,
so removing them changes no image and discharges no obligation — it only deletes a documented contract.

**Verdict: leave all 44; they need a new lowering (the epoch policy) to be the substitute, not the native fallback.**
The focused tests that touch this family, if a change is ever made: `runtime/tests/test_core_fields.py` (uses
`test-migrate-core_fields`, `test-migrate-object_fields`, `test-migrate-static_roots`),
`tools/componentizer/migrate/test_layout_metadata.py` (`test-migrate-version_pass`, `test-migrate-epoch_metadata`),
`runtime/tests/test_component_epoch.py` (`test-migrate-typed_migration`). Note `append_layout.cpp` and
`value_relayout.cpp` are built **only** as `test-migrate-append_layout` / `test-migrate-value_relayout`
(`tools/toolchain/targets.cmake:419-432`), and no Python test references either — they have no production build
target at all.

---

## Group B — `tools/aot/` (4 rows): 2 deletable, 2 not

| row | text at 51a54a96bb | receiver if deleted | verdict |
|---|---|---|---|
| `build.py:206` | `raise RuntimeError('unhandled native Kbuild producer: '+...)` | **the native fallback, exactly.** The walk collects objects whose recipes it understands into `source-modules.json`; an object it skips contributes no unit, so its functions get no tier entry, and `tools/aot/link.py:166,183` makes `tiers.get(section,'native')` the default -- no tier entry means `native`. So deleting the raise leaves the unrecognised producer's functions native, which is the rule's own outcome | **deletable, with one condition**: the walk must reach the raise only after the object is recorded as skipped, otherwise the build proceeds with a silent hole and nothing counts it. Unreachable today -- every one of `vmlinux.a`'s 1,322 members resolves to a handled shape (`-c` 1,320, `objcopy` 2, **0 unknown**), and the only `printf` producers in the tree are under `build/bpftool/`, which is not a `vmlinux.a` member |
| `build.py:248` | `raise ValueError('Use an IBT or LTO configuration: the final link must consume vmlinux.o')` | a **configuration** precondition: it reads `work/.config` after `olddefconfig` and refuses a config whose final link will not consume `vmlinux.o`, so the AOT link's input would be absent. Nothing per-function follows from it, and no test asserts on the message (checked) | **not deletable** (a link-input precondition, not a body decision) |
| `native_sequence_probe.py:242` | `if checks != b'1023': raise RuntimeError('AOT differential comparison failed')` | nothing — it is the **test's verdict**, computed in the guest from expected vs actual, EFLAGS and the r12 clobber (`runtime/tests/native_sequence_aot_control.c:44-54`) | **deletable, and it should be**: deleting the comparison cannot route anything to native; the AOT path it guards is a differential test, not a lowering decision. This is the one row in the whole set whose removal changes no image at all. |
| `native_sequence_probe.py:352` | `if status != b'0': raise RuntimeError('AOT boot differential comparison failed')` | same, for the boot probe | **deletable** for the same reason |

**Verdict for B: delete the two `native_sequence_probe` assertions only if the coordinator wants a test that cannot
fail; they are verdicts, not gates.** They are not "checks that refuse a construct", so removing them is cosmetic
with respect to the image and removes the test's ability to report a mismatch. I recommend **keeping** them and
recording that reason, because a differential test that cannot fail is worse than one that can.

---

## Group C — `tools/eval/whole_image/` (22 rows): none deletable; each is a measurement-integrity check

These run in the **measurement** path (census, live, resume), not the compile path, so "the whole-function native
fallback" has no meaning for them: nothing here decides a tier. Each guards a statement the six numbers depend on.

| file:line | text at 51a54a96bb | what breaks if removed |
|---|---|---|
| `hub_sources.py:51` | `raise ValueError('frozen runner has no unique assembly pass recipe')` | a frozen runner with 0 or 2 assembly-pass flags would be read with an arbitrary one, silently changing what "the image" means for a historical run |
| `context_admit.py:10` | `assert len(selected)==22` | the body-admission cohort would silently change size, so "entry refused, body compiled" would be measured over a different population |
| `context_admit.py:19` | `assert all(p.is_file() for p in [source,obj,fields])` | a missing completed artifact would be reported as a compiled body |
| `checkpoint_delta.py:15` | `raise ValueError('unknown verdict scope: '+scope)` | an unknown scope silently becomes "not own" and inflates the delta it reports |
| `checkpoint_delta.py:31,33,34` | duplicate/unmatched original names | two names would overwrite each other in the before/after join, so the comparison would report on fewer functions than it claims |
| `checkpoint_delta.py:87` | `raise ValueError('baseline must be a completed census')` | a partial baseline would be published as a baseline, changing every delta computed against it |
| `scope_affected.py:34,46` | ELF64/relocatable and symbol-stride checks | wrong header assumptions read garbage names, so "affected scope" would be wrong without saying so |
| `scope_affected.py:69` | `if row['id'] in required: raise ValueError('unchanged compiled object unavailable')` | a required object that is missing would be treated as "no dependencies", understating the closure |
| `hub_checks.py:144` | `raise RuntimeError('full watcher assembly census is unavailable')` | a census would run with no catalog and report a number for a different assembly set |
| `hub_checks.py:235` | `else: raise RuntimeError('compiled dependency closure did not settle')` | an unconverged closure would be accepted as converged |
| `hub_checks.py:330,333,336` | duplicate/missing/mismatched scoped load triplets | the audit would report "complete triplets" over a set with holes, and `own_body_evidence_matches` would be asserted over unchecked rows |
| `run.py:1000` | `raise ValueError('zstd result stream requires its frozen result-codec')` | a result stream would be parsed by an unfrozen codec, changing decoded verdicts |
| `run.py:1054` | `raise RuntimeError('loaders still missing records after individual guest retry')` | a loader that produced no record would be counted as "not admitted" instead of "unknown", turning a missing observation into a verdict |
| `run.py:1439` | `raise ValueError('resumed diagnostic changed its selected roots')` | a resume would silently measure a different root set than the run it resumes |
| `run.py:1602` | `raise ValueError('saved diagnostic report changed its selected roots')` | same for the saved report |
| `component_census.py:480` | `raise ValueError('whole-image component census needs --component-config with matching source_ir, catalog and compiler recipe')` | a component census would run against a mismatched recipe and label the result with the requested rung |
| `component_census.py:495` | `raise ValueError('component census needs --kernel-build or an image in its recipe')` | a census would read the image the tree happens to hold (this is the same defect CONFIGS recorded for `kernel.config` on 2026-11-20) |

**Verdict: leave all 22. They are the measurement's own integrity, and the six definitions depend on them.**

**Which of them are on a live path, checked rather than assumed:** of the seven files, only `run.py` and
`component_census.py` are imported from outside `tools/eval/whole_image` -- `run.py` by five experiment drivers
(`experiments/eval/snapshot-compiler.py`, `experiments/p-asm-files/verify-batch.py`,
`experiments/wk-busybox-open/scoped.py`, `experiments/wk-module-cut/followup.py`,
`experiments/wk-whole-kernel/scheduler-bulk-bindings/resume_host.py`) and `component_census.py` only by
`image_tiers.py` and `run.py` inside the package. `checkpoint_delta.py`, `context_admit.py`, `hub_checks.py`,
`hub_sources.py` and `scope_affected.py` have **no** importer outside tests and `archive/`. So five of the seven
files are unused code today; their refusals still cannot reach the native fallback, because none of them selects an
execution tier -- they classify a census after the fact. That is a different cleanup candidate from the migrate
family: **remove the unused modules** (not their checks), if the coordinator wants deletions.

---

## Summary

| group | rows | deletable under "leaves it to the native fallback"? | why |
|---|---:|---|---|
| `tools/componentizer/migrate/` | 44 | **no** | the substitute is the migration **epoch** (a BPF conversion), not native; and the whole family is unconnected today (`prepare_layout_update` has no caller) |
| `tools/aot/build.py:206` | 1 | **yes, with the skip recorded** | an unhandled producer's functions land in the native set by `link.py`'s default tier; unreachable today (0 unknown among 1,322 members), and no test exercises it |
| `tools/aot/build.py:248` | 1 | **no** | a link-configuration precondition (IBT/LTO), not a per-body decision |
| `tools/aot/native_sequence_probe.py` | 2 | mechanically yes, but they are test verdicts | deleting them removes the test's ability to fail; recommend keeping |
| `tools/eval/whole_image/` | 22 | **no** | measurement-integrity checks; no tier decision happens there |

**Net: 1 of 70 rows qualifies and is now deleted** -- `tools/aot/build.py:206` (see "Applied" below). The other
69 do not.

## Applied: `tools/aot/build.py:206`

The one qualifying row is deleted, per the rule that the construct then falls to the whole-function native fallback:

- The raise is gone; an unrecognised producer records `{object, command}` and the walk continues.
- The record goes to `inputs/unhandled-producers.json`, beside `source-modules.json`, so a skipped object's
  functions are countable as native rather than a silent hole (`tools/aot/link.py:183` already defaults an untiered
  function to `native`).
- Reachability before the change: every one of `vmlinux.a`'s 1,322 members resolved to a handled shape (`-c` 1,320,
  `objcopy` 2, **0 unknown**), and the only `printf` producers in the tree sit under `build/bpftool/`, which is not a
  `vmlinux.a` member. So this changes no image today; it removes a refusal that could only ever abort a build.
- Focused test: `tools/aot/test_rung.py::test_make_tree_sync_extraction_and_retained_native_inputs` -- **passed**
  (10.9 s). No other test names this path.
- Proven directly, outside the test: a hand-made `vmlinux.a` whose only member's recipe is
  `some-unknown-tool --frobnicate thing.o` returns `modules == []` and writes
  `unhandled-producers.json == [{'object': 'thing.o', 'command': 'some-unknown-tool --frobnicate thing.o'}]`. Before
  the change the same input raised.

The two `native_sequence_probe` assertions are the only other rows removable without touching an image, and deleting
them makes a differential test unfalsifiable, so they stay with that reason recorded.

If the coordinator wants more deletions, the honest candidates are the **unconnected** `append_layout.cpp` and
`value_relayout.cpp` (15 rows between them): they have no production `tool()` target and no Python test reference, so
deleting the *files* would remove 15 refusals and no behaviour. That is removing dead code, not relaxing a check, and
needs `docs/code-map.md` updated in the same commit. Not done here.

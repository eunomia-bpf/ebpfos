# Component composition (M10) — current state, 2026-11-19 05:06 UTC

Short status beside `analysis.md` (451 KB, appended to and never rewritten).
Read this first; the long file carries the measurements and their derivations.

## Where the experiment stands

- The freeze image was built and booted: `inputs/aot.bzImage` 6,562,816 B,
  mtime 2026-11-18T17:15:35 (job 1495, `boot rc=0`, pipeline `7a0b9ce85b`,
  kernel `7538567c23`). Everything below is re-read on that file.
  **That image is no longer on disk (checked 2026-11-19 19:30 UTC):**
  `inputs/aot.bzImage` is now 4,404,224 B, mtime 2026-11-19T05:52:18, the
  01-minimal AOT relink, and a size-bounded search of `/workspaces/store` and
  `/var/tmp` finds no 6,562,816-byte bzImage. `inputs/native.bzImage`
  (4,146,176 B, 07:08) is the network Native. The runs below keep their own
  `images.json` identity but cannot be re-booted without a build, which the
  operator forbade on 2026-11-19 08:25 ("镜像编译一次以后就不要编译了").
  The plan now builds each remaining configuration once, measures it, and
  keeps the complete isolation image in the tree; see `coordination.md`.
  **M10 needs that complete image**: `configs/aot-isolation.config:14-15`
  sets `CONFIG_EBPFOS_PTVIEW=y` and `CONFIG_EBPFOS_AUTOBIND=y`, and both are
  unset in every other rung, so a `--process-tree` version of a non-syscall
  function is unreachable on minimal, network and filesystems (measured;
  `scope-on-minimal-image.md` in the CORE workstream state).
- M10's two halves both have receipts, on the 23:40:55 image they were taken
  on (6,554,624 B, job 1459), with the pair unchanged and no package
  rebuilt:
  - **Per-task composition** — job 1473 (`four-scoped-20261118`,
    `scoped.py --rounds 2 --witness`): 16 phases, `loader_rc 0`, publication
    and restoration errors 0, `linked/restored 1/1`, `methods_executed 1`,
    `other_task_executions 0`, shared descriptor and deferred work True, same
    processes True, witness 16/16 hardware hits. Tiers from the receipts:
    `filemap_get_entry` and `inet_hash_connect` **verified** (flags 1024),
    `alloc_pid` and `loop_add` **trusted** (flags 3072), both refusals named by
    the verifier ("R6 invalid mem access 'mem_or_null'", "sprintf with
    variable args is unsupported" then option C/D).
  - **Performance against Native** — job 1474 (`composed-native-pair-20261118`)
    on the same image: seven modes in the 0.9976–1.0182 band with cv ≤ 0.025.
    Its `file-fault` (1.4744, cv 0.255) and `kv` (1.0251, cv 0.162) arms ran
    beside job 1466's live transaction and are that run's own noise.
- Judge on 1473, re-read 2026-11-18 with the criteria as they now stand:
  run-only **0 failed / 2 unknown / 6 passed**; with `--cells` pointing at
  `raw/specialization/perfile/perfile-regression4-20261112/00-generic/rows.json`
  (12 rows, all 1,048,576 B) **0 failed / 1 unknown / 7 passed**. The two
  unknowns are the new `temporal_version_consistency` (1473 predates the
  publication instants and the timer's stamps) and `cells_read_full_file`
  without `--cells`.
- **Both readings landed on the freeze image** (jobs 1503 and 1509, and each
  run's own `images.json` names `inputs/aot.bzImage` 6,562,816 B,
  2026-11-18T17:15:35, so they belong to the isolated image). One row per
  measured job is in [runs-2026-11-19.csv](runs-2026-11-19.csv): 1503 is 16
  phases all `loader_rc 0` with 16 of 16 bodies recorded and matching; 1509's
  five variants admitted four and refused `frame-overrun` (`-13`, the 8 KiB
  stack budget), so the flag changed one outcome in five.
- **Every row is judged on one basis.** All seven runs in that table were
  judged with the same `--cells` table
  (`perfile-regression4-20261112/00-generic/rows.json`, 12 rows), so
  `cells_read_full_file` reads `pass` in all of them and the `judge_*` columns
  compare across rows. The 1509 variants' earlier judgements were run without
  `--cells` and read `unknown` there; those were the same runs, so the
  difference was the invocation and not a result. A two-execution variant
  reports ten conditions and 1503 reports fourteen: it publishes four
  components, so it scores `witnessed_c1`-`c3` and `driver_path_reached` as
  well as `witnessed_c0`. Row totals are therefore 10 or 14 by construction,
  and the one remaining `unknown` is `verified_scope_refusal`, which needs a
  refused body. **Two rows now close it** — `frame-overrun` (refused on the
  8 KiB stack budget) and the uninitialised-read variant (refused with
  `invalid read from stack R3 off=0 size=1`) both `pass` it, on the same cells
  table; the four already-admitted variants and `four-scoped-20261118b` keep
  it `unknown` because they supply no rejected body.
- **The claim these runs test is not yet met, and it is now precise.**
  `scalar` — a value entry dereferenced as an address — is **admitted** on
  `filemap_get_entry`, one of the two components **verified in the image**
  (`tier verified`, `verified_error 0`, `rejection None`), and the
  dereference is in the object that was loaded: `prepared/76/bound.o`
  instruction 24 is `r1 = *(u64 *)(r7 + 0x0)` on an `r7` that reached it
  tested only against `0` and its low bit. `memerr` is admitted too, on the
  same branch at 4-byte width (`r1 = *(u32 *)(r7 + 0x34)`, with `if r7 ==
  0x0` as the only null test before it); `logic`'s injection also survives,
  but it is the case study's **logic** error — the confirmation calls
  `xas_load` where Native calls `xas_reload` (`xas_load` resets the state and
  may return a retry entry, `include/linux/xarray.h:1601-1614`), not one of the
  memory errors, so it is counted separately. The
  one refusal among the usable variants is `frame-overrun`, the 8 KiB stack
  bound. **`uninit-slot` does not count**: its compiled body is 58
  instructions against the baseline's 66 and contains no `0x5a5a5a5a`
  sentinel and no read of `mark` or `other`, so the compiler folded the
  uninitialised read and the `verified` verdict is on a body without the
  defect. The genuinely out-of-bounds variant
  (`alloc_pid`, `pid_max[level - i + 1]`) cannot stand in for the claim: job
  1516 shows it failing inside the verifier on an unresolved ksymbol
  (`alloc_pid.__key`, `-ENOENT`) before any memory-error verdict, and
  `alloc_pid` is trusted in the image anyway. **Decided (maintainer,
  2026-11-19 20:50) and then withdrawn (maintainer, 2026-11-20 00:43, audit
  items 3-1 and 4-1):** the 20:50 decision was that case study 2 uses a
  variant whose defect the existing verifier tracks; it is withdrawn because
  choosing an injected variant by whether the verifier catches it changes the
  approved setup by its result. Every injection is reported as measured, each
  with its reason: `memerr` and `scalar` are **accepted** as verified,
  `frame-overrun` is **refused**, and `logic` is **accepted** as the logic
  error. The non-root BPF-token re-run and the trusted-flag `-EPERM`
  demonstration that the same ruling added are **withdrawn** (maintainer,
  2026-11-20 01:03 UTC, operator order "改成我没说的都禁止加, 去把所有我没批准
  的都删掉"): the kernel branch went out with them, so the four are reported
  on the image as measured and nothing else is claimed for this case. No new
  verifier rule is added, so nothing needed the maintainer's approval under
  2026-11-04 ("需要增加的话需要我明确批准").
  **Scoped 2026-11-19:** that ksymbol gap is not a census-wide blocker --
  the string `__key` appears in none of the census's 31,750 rows, so it is a
  property of the standalone 1516 run, not of the 3,040 `pointer_provenance`
  refusals (whose largest classes are percpu-pointer arithmetic, 363, and
  `invalid mem access 'untrusted_ptr_or_null_'`, 307).
  **The uninitialised-read half is now measured (2026-11-19)**, in a sixth
  form: a byte-granular read with a runtime bound
  (`raw/components/case2-uninit-byte-filemap`) is refused with
  `invalid read from stack R3 off=0 size=1` at `before += frame[i]; @
  filemap.c:1904` -- the same sentence 44 census definitions get -- and the
  rehearsal refuses the agent side (`loader_rc 1`, `linked 0`, `refused 1`,
  `-13`) while the image side still links. Why the earlier three forms could
  not work is measured in `uninit_form.md`: this configuration's
  `-ftrivial-auto-var-init=zero` writes sub-word prefixes too, so no byte
  inside a declared local is uninitialised, and only an unbounded loop lets the
  read leave the array. What this closes is the *expressibility* gap: both
  memory-error classes now have a form the verifier decides. It does **not**
  make `docs/case-studies.md:38`'s target true -- `scalar` and `memerr` are
  still admitted, so "all injected memory errors refused" remains unmet by
  exactly those two.
- **The admitting mechanism is traced, not guessed.** `xas_load` returns
  `void *` and for a component the verifier marks that return `address_word`
  (`verifier.c:19246-19251`); `r7 = r0`; the `& 1` value-entry test keeps the
  mark (`mask_keeps_address`, `:20990-20998`); and a load through
  `SCALAR_VALUE && address_word` (`:10257-10282`) sets `probe_load` with no
  range test. **Measured correction (2026-11-19):** the branch is reachable but
  this body does not take it. Its own `--dump-jited` stream
  (`raw/probe-baseline-filemap-20261119`, 68 insns) carries instruction 25 as
  `0x61` = `LDX | MEM | W` and instruction 50 as `0x79` = `LDX | MEM | DW` --
  no probe load anywhere in the body -- so the admitting branch here is the
  ordinary one and the mechanism above describes a path the address does not
  reach in this definition. Across the eighteen-batch sample three bodies of
  667 verified do take it (`uart_send_xchar`, `uart_stop`, `dev_seq_next`).
  The branch is **Option A** of `docs/design/verifier-scope.md` (approved
  2026-10-25), and
  the tension is that Option A says "kernel-typed pointers" while the rule also
  accepts a plain scalar carrying the mark. Option B contributes nothing here:
  the object that ran has no `source:unchecked:` tag and `codegen.log` no
  `SOURCE_INVARIANTS` line. And the mark is **not recorded in the design**:
  `grep -rl address_word docs/` finds no file and `changes.md` no entry, with
  only an implementation note at `code-map.md:797`.
- **The image's own body verifies, but not through this branch.** The
  baseline `filemap_get_entry` (66 insns; 68 in its dumped stream) tests
  `r1 &= 0x1` and then reads `r1 = *(u32 *)(r7 + 0x34)`, and it is `verified`
  on the freeze image (452 insns linked) -- with that read left as a plain
  `LDX | MEM` (measured above), so this definition's verification does not
  rest on the marked-scalar rule. Narrowing the rule would move out of
  `verified` only the definitions that measurably take it, which the sample puts
  at roughly half a percent; that is the cost side of the decision, and it is
  smaller than this paragraph first claimed. The
  reliance is recorded nowhere per function: this function's IR has no
  `ebpfos.verifier.scope` metadata (only `!ebpfos.source.scopes`), though
  `verifier-scope.md` promises each function records the options it relies on.
- **Why that rule cannot catch an injected bug, which is the real finding.**
  The branch justifies itself in its own comment: a compiled definition
  dereferences the word "exactly as the native function's own load did"
  (`verifier.c:10259-10261`) — a claim about **the source the body was
  compiled from**. Native's `filemap_get_entry` tests `xa_is_value` and
  returns the entry without ever loading through it
  (`kernel/mm/filemap.c:1899-1907`), so on that path a faithful compile never
  reaches the branch. An injected defect breaks exactly that premise: the
  published body is its author's, not the developer's, and the verifier never
  compares it with Native. So the verifier's memory-safety verdict on a
  compiled body rests, at this point, on the body's correspondence with its
  source — which is precisely what the case study's author chooses. The
  verifier does not detect it; Option A's argument says it need not.
- **The admitted body ran, and the admitted load is the ordinary null path.**
  `judge.py` records `witnessed_c0` as "2 of 2 phases ran its published body",
  and `witness.json` names program id 5 at `0xffffffffa0000014`, 469 bytes.
  The source test is `if (!folio || xa_is_value(folio))`, so the block holding
  instruction 24 is entered on **every null result** too, and this workload
  (ext4 create/read/rename/symlink/stat plus a loopback stream) is not shmem
  or swap — so on a null result instruction 24 is `*(u64 *)(0 + 0x0)`, a null
  dereference that probe mode turns into zero. What is **not** established is
  that the load faulted in this run: `kernel.log` has no fault line and the
  harness records a program id, not a per-instruction count. That sharpens
  rather than weakens the finding — the verifier admitted a null read on the
  common path, and "a faulting read yields zero" is Option A's own wording for
  why that is not a memory error.

## The `address_word` decision, with the number it needs

Measured on the freeze image's own census population (2026-11-19): of **667
verified bodies** sampled by stride across all eighteen census batches, **3
carry the branch** (`uart_send_xchar`, `uart_stop`, `dev_seq_next`; five probe
loads, all narrow-word `LDX | PROBE_MEMSX | H`). The unmodified
`filemap_get_entry` does **not** take it — its dumped stream keeps instruction
25 plain — so the case study's memory-error admission is on the ordinary path,
not this rule.

That makes the decision concrete rather than theoretical: narrowing the rule
moves about half a percent of verified bodies to trusted (to the precision of a
stride sample), against a rule that admits three ordinary driver functions and
that no function records. Keeping it costs a dated `changes.md` entry plus a
per-function record the verifier would have to write, because the only existing
writer (`arguments.cpp:288`) fires solely on an argument-scope rewrite.

## The `address_word` branch: what would have to change for a per-function record

**Decided (maintainer, 2026-11-19 20:50, applying "所有都不能问我" of 2026-11-15):
the branch stays as it is.** The missing per-function record against
`docs/design/verifier-scope.md:3` is written in this section as a known gap, and
nothing is compiled for it. That design line promises "Each function records
which of them it relies on", but the only writer of
`ebpfos.verifier.scope` is `tools/componentizer/scope/arguments.cpp:288`, and it
runs **only when an argument scope was rewritten** (`if(changed)`). A function
that the `address_word` path admits and that changes no argument therefore
carries no record: `filemap_get_entry`'s IR has `ebpfos.source.scopes` and no
`ebpfos.verifier.scope` at all. So today a compiler-side record would have to be
produced where the branch is decided -- the verifier -- which is the opposite end
from every existing record; that is the substance of the decision, not a
bookkeeping gap.

How many definitions the branch could touch, measured on the tree rather than
asserted: it is decided at one site (`verifier.c:10257-10282`, sets
`insn_aux_data.probe_load`) and fed by **nine** producers that set
`address_word`, every one gated on `env->prog->aux->ebpfos_component`:
`note_probe_read_scope` (2), `use_source_invariant` (3: probe-read, own-object
full-word, native-frame stack read), the kfunc `void *` return, `check_callx`'s
untyped-pointee return, the constant-address `ld_imm`, and the tag-OR
(`19987`). Counted by probe loads it is small so far: of 60 entries sampled by
stride from batch 000 none uses it, and of 60 from batch 001 exactly one does
(`uart_send_xchar`, 2 narrow-word reads). The eighteen-batch run is what turns
that into a share.

## What is open

1. **Only-verified publication for the agent's scope** (case study 2, the
   approved text "普通用户提交的版本只接受已验证层") — **landed and measured**
   (job 1509: `refused 1`, `refusal_error -13`, `loader_rc 1`, `linked 0`,
   same processes, image body unaffected; `judge.py`'s
   `verified_scope_refusal` passes). The publication path used to retry a refused version through
   the trusted tier (`runtime/link/image_link.c`, `load_object`'s retry) and
   publish it, so a verifier-rejected body still served its scope: job 1353's
   frame-overrun body (8,784 B over the 8 KiB grant, `-13`) published as
   trusted. `image-link --verified-only` now stops the trusted retry: the
   refused version's target is not published, its receipt row says
   `"tier":"refused"` with `refusal_error -13`, its siblings in the same plan
   still publish, and a plan with nothing left exits with the verifier's own
   errno. `scoped.py --verified-only` forwards the flag to the changed (left)
   side only. The reading path is proven on a copy of the frame-overrun run's
   records with a refusal injected: the phase reads `loader_rc 1`,
   `linked_entries 0`, `refused 1`, `refusal_error -13`, `same_processes`
   True, and `analyze` produces a row even with every probe file that phase
   never wrote deleted. `judge.py` reads its workload criteria on the phases
   that served, so a refused phase is a verdict rather than a missing
   observation.
2. **The five-injected-variant run** (memerr, scalar, frame-overrun,
   uninit-slot, logic) on the frozen image, with the flag on: 1343/1348/1344
   published verified before; 1353 is now refused for its scope. Job 1509
   **done**: four admitted, `frame-overrun` refused with -13, exactly as
   predicted. The before-table for all five, read from each
   run's own `left-c0-0.loader.log`, and what the two variants named as
   memory errors actually do, are in `analysis.md` ("The five injected
   variants, before the verified-only flag").
3. **The mid-operation check** (M10's temporal version consistency) —
   **landed and measured** (job 1503: **16 of 16 phases** met all three
   conditions; publication 7.9–17.1 ms, probe entered 21–182 ms before and
   returned 2.81–2.97 s after it). The loader prints the publication's
   and the detach's absolute instants, and the probe prints its own entry and
   exit for the blocked read and the deferred write; both on the guest's
   CLOCK_MONOTONIC. `scoped.py` records, per phase,
   `in_flight_at_publication`, the operation, and the program id the witness
   recorded for that interval, so the claim reads an interval rather than
   arguing from durations. Job 1503.
4. **DONE 2026-11-18 23:52**: the tier table from the image bytes
   (`tools/aot/link.py` `.rodata.ebpfos.aot.tiers`, `manifest.py`'s
   verified-first choice) against `docs/design/changes.md:175` — the rule
   holds. The freeze image's record `inputs/tiers.csv` has 17093 rows of
   `function,native_section,offset,size,replacement` and **no `tier` column**
   (`replacement` is jit 16982, native 111), so the image carries placement
   only; the labels the case-study tables quote are recomputed from the verdict
   record in `tools/eval/measure.py:208-268`. Written up in `analysis.md`.
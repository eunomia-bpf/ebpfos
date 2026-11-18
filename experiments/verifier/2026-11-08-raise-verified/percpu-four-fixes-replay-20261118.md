# Four verifier repairs, replayed on the image that carries them

Census 934 exposed four refusals that were our own work, and every one of them
had appeared as a *new* family in that census. The repairs are
`b256d1a03`, `4f3bf8ff4`, `536247266`, `9472e7947`. Native job 939 rebuilt the
one image from `9472e7947` (image 5,014,528 B / mtime 1794961183, vmlinux
153,145,200 B / 1794961162), and each family's own object was replayed on it.

Method: `tools.aot.replay_batch`, one batch (`batch-000`), one object, 6144 MiB,
1 load job, 300 CPU-seconds — the census's own guest, its own verdict path.
Each row below is one object; the retained census row it replaces is named.
Raw output: `raw/replay-verify-20261118T0035Z/`.

| family (934 rows) | object | function | 934 | new base |
|---|---|---|---:|---|
| `invalid mem access 'ptr_or_null_<t>'` (799) | `object-0_1055.o` | `__do_trace_pcie_link_event` | rejected | **verified** |
| `verifier bug: invalid PTR_TO_BTF_ID` (116) | `object-0_1804.o` | `trace_vbprintk` | rejected | **verified** |
| `Helper has invalid btf_id in R1` (68) | `object-0_492.o` | `bpf_trace_run2` | rejected | rejected, new diagnostic |
| `invalid negative access` (1,002) | `object-0_1008.o` | `part_inflight_show` | rejected | rejected |

## What each result says

**`9472e7947` works.** `__do_trace_pcie_link_event` loaded. It passes a
nullable per-cpu field to `this_cpu_ptr()` and dereferences the result with no
null test; the verifier no longer invents a NULL that the addition removes.

**`b256d1a03` works.** `trace_vbprintk` now walks the per-cpu object instead
of tripping the dispatch switch's `default:` and calling itself a bug.

**`4f3bf8ff4` works, and the row stops one layer deeper.** `bpf_trace_run2` no
longer prints `Helper has invalid btf_id in R1`; it now fails at instruction
38 with `R1 invalid mem access 'scalar'`, three instructions after
`bpf_this_cpu_ptr` returned `ptr___percpu_layout()` and the lowering added a
constant and the per-cpu offset. That is the `scalar()`-base shape the
handoff already names as needing a helper/BTF contract, not this fix's target.

**`51e0ffc78` does not reach 883 of the 1,002 rows, and the reason is
structural.** The census's `invalid negative access` family prints a bare
`ptr_<t>`, never `untrusted_<t>` or `trusted_<t>`. Of the 1,002 rows, **883
carry `func#<n> relies on verifier option B`** in the same log. Option B strips
`PTR_UNTRUSTED` and adds `PTR_TRUSTED` inside `use_source_invariant()` at
verifier.c:9884, and that runs *before* `check_ptr_to_btf_access()` — so the
guard `reg->type & PTR_UNTRUSTED` added on 2026-11-17 19:55 tested the state
*after* the rewrite and was false for every one of them. `probe_read` carries
the same fact sampled at access time (verifier.c:9913), and it is exactly what
option A tests 60 lines further down.

Fix: test that fact instead (`cdda6bfb9`). Not a new check; the same
disjunction option A already uses, applied to the branch that was already
written to need it ("an untrusted pointer's load is already fault-guarded").

## What is not measured here

- 119 rows of the family have no option-B line and keep `untrusted_` or
  `trusted_` types at the load; 24 of them are `trusted_ptr_*`, which the
  guard still excludes by design (a trusted read is not fault-guarded, so a
  negative displacement from one is a real out-of-object read until the walk
  says otherwise). The `cdda6bfb9` measurement is the next census.
- These are one object per family, not a family-wide count. The count is the
  census.

# A1 high-frequency switching: why the three boots fail, and what is still missing

A1 asks for the 2472 retirement regression: at least 100 repeated switches
inside one boot, zero dispatches into invalidated code, and retained-memory
reporting. This record states, from the retained raw files, exactly where the
three preparation boots stop, so the next attempt starts from a known point
instead of repeating them.

## The three boots and their one failure

`experiments/usecases/component-composition/high-frequency-20261123/phobos-2356/`,
`-2357/`, `-2358/`: all three receipts are `Failed`, controller rc 1.

The host driver raises before summarising (line number as of today's tree; the
job log recorded 1523 for the same `raise` before that file moved):

```
File "experiments/usecases/uc1-specialized/application_cases.py", line 1584,
  in summarize_switch_workload
ValueError: publication controller failed with status 1; raw retained
```

so the failure is upstream of the summary, inside the guest.

## What the guest did

Both arms of 2358 (`guest/A.*`, `guest/B.*`):

| observation | value |
|---|---|
| arm return code | 1 (A and B alike) |
| loader log | `loading object-1.o.gz`, `loading object-0.o.gz`, then `functions verified 0 trusted 0 native 0 pipeline_bugs 2 refused 0` |
| transaction | `publication_attempted: false`, `linked_entries: 0`, `loaded_programs {verified:0, trusted:0}`, `returncode: -2` |

Two programs are involved, `filemap_splice_read` and
`splice_folio_into_pipe`, and each reports `tier: pipeline_bug` with
`load_error: -2` (`ENOENT`).

## The one informative line

For each program the loader printed:

```
object-1.o.gz: no legacy compiler stack size for filemap_splice_read; kernel checks BTF frames
libbpf: prog 'filemap_splice_read': BPF program load failed: -ENOENT
```

The first line is expected, not the fault: `runtime/link/image_link.c:279`
prints it whenever a program has no legacy frame-table entry, and then falls
through to `kernel_frames`, which deliberately supplies no guessed stack sizes
("C4 emits complete frame contracts in BTF"). So the loader behaved as
designed.

The load then fails in the kernel with `-ENOENT`. The kernel's load-time
`-ENOENT` sites in the frozen tree are BTF-id lookup failures, the clearest
being `ldimm64 insn specifies invalid btf_id` at
`kernel/kernel/bpf/verifier.c:1734` (and the `.data..percpu` datasec search at
23765). The verbose verifier text did not reach the retained stderr, so which
site fired is **not** established here. What the raw files do establish:

- the two programs never load, so no publication is attempted;
- therefore no switch is executed, and A1's 100-switch requirement is
  untouched by these boots;
- the cause is in loading the two prepared objects, not in the workload, the
  controller timing, or host contention.

## What this means for A1

A1 is not "unfinished measurement"; it is blocked by a concrete load failure
of two specific prepared programs. Three boots reproduce it identically, so it
is deterministic for this pair, not flaky.

## Next step, stated as a test

Re-run one boot with the verifier's verbose output retained (`bpf_log_level`
raised, or the loader's log file kept) to name the exact `-ENOENT` site. That
turns "invalid BTF id somewhere" into one line of evidence, and decides
whether the object's BTF ids or the kernel's BTF need the fix.

## Limits

- `pipeline_bugs 2` is the loader's own count for the two programs; it is not
  independent evidence about their code.
- Only 2356-2358 were read, all on the same image; no claim is made about
  other scripts or a later image.
- No source was changed and nothing was rebuilt for this record.
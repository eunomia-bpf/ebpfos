# Own each ready source unit before it waits in the compiler queue

The sixth ordinary rung rebuild failed in source compilation when a worker tried
copying `/var/tmp/compiler-source-ekxys_6y/0/3350.bc` into its durable output.
The actual exception is `FileNotFoundError`, not a compiler rejection. Its retained
metrics report `complete: false`, 18,267.711 seconds, two workers and peak sampled
process-tree RSS 2,980,462,592 bytes. The failed ordinary invocation and original
inputs/results are retained by the REPRO parent under `results/repro-rung1/attempt-006-*`
and `/workspaces/repro-inputs`.

The old producer read every announced unit into its content cache but yielded its
scratch pathname to an eagerly submitted future. Only when that future eventually
ran did its worker copy the scratch file to `compiled/ID/source.bc`. This left the
queue dependent on scratch after the bytes had already been read. The complete
extraction record `6e33885cf0323fbaa545af93840c803c3e497ad044cca287348b023f8b6ea4ff`
still contains all 21,272 original rows. Its blob for unit3350,
`5cc028cff1e92007a4d0c1af7a742ddf5548a79496e1b9c472e25c67249d3d79`, is present.
That unit is `trace_raw_output_workqueue_queue_work`. These are input/provenance
observations, not coverage or rung verdicts.

The evidence establishes a missing scratch input when a worker attempted to copy
it. It does not establish who removed it or when. In particular, no cleanup owner
is attributed. Python's traceback displayed current source text at old runtime
line numbers: `e17bf8ad34` had changed journal-resume handling while the process was
running. That existing change did not move fresh-unit retention before submission.

`tools/componentizer/whole_kernel/compile_source.py` now atomically writes the
bytes already read for the content cache into the ordinary run's durable
`ID/source.bc` before yielding the row. It then retires its scratch copy. Workers
consume that durable input directly, eliminating the later scratch read. Cached
extraction already materializes its inputs before yielding and keeps that path.
Backend retry, journal identities, compiler stages and compiler decisions retain
the existing implementation. No queue limit, new command or wrapper was added.
A missing file before the producer's first read remains a real extraction/input
failure; this repair does not fabricate unavailable bytes or a successful receipt.

## Validation

The existing test module now blocks the sole compiler worker until all three
inputs have been submitted, deletes the extractor scratch tree, then releases
that worker. This exercises both a single module and three modules, checks source
and output bytes, the final/partial receipts and `complete: true`, and repeats
through the normal content-keyed extraction cache with extractor execution
forbidden. It therefore observes retention before queue consumption rather than
assuming fast workers copy inputs soon enough.

Against the old source blob at HEAD `0600a5a78c930665a0aacc44d8c65c0c751e359a`,
both new cases fail with `FileNotFoundError` at the old worker's copy. Loading that
old module in a separate Python process avoided changing the shared working tree.
The candidate passes these two cases plus the four existing independent-extraction
and live-checkpoint controls: six passed, three deselected. Captured commands:

```sh
python -m pytest -q --confcutdir=tools/aot tools/aot/test_compile_class.py \
  -k 'queued_units or failed_extraction or checkpoint_records' \
  --basetemp=/workspaces/repro-inputs/queue-retention-confirm
```

The focused run skips unrelated root fixture provisioning only; it executes the
controller tests themselves. An initial `--guest` selection deselected every host
case (exit5) and supplies no passing evidence. The complete normal test module then passed all nine cases in225.17seconds,
including the real compiler stages, cache identity changes and backend/journal
re-emission behavior. Its command was:

```sh
python -m pytest -q tools/aot/test_compile_class.py \
  --basetemp=/workspaces/repro-inputs/queue-retention-suite
```

A second replay uses the actual sixth-run extracted inputs3349,3350,3351, including
the exact missing unit. It copies their bytes from the original complete extraction
record into an owned fixture and streams the original manifest rows. Its compiler
cohort symlinks the sixth run's existing tools, and its native image is that run's
`/workspaces/repro-inputs/native.vmlinux`. It invokes ordinary `compile_source` and
all its real compiler stages twice in `/workspaces/repro-inputs/queued-input-retention`:
once with scratch intact, once deleting scratch after all units are queued but
before allowing any worker to start. All three reach `compiled` in each run;
receipts, durable source, final LLVM input and BPF object bytes are identical.
This is a focused pipeline/input-lifetime proof, not a complete rung, verifier,
runtime or performance result. No original pipeline input/output/tool was modified.
The parent owns the subsequent ordinary full rebuild and A/B verdicts.

Raw evidence is under `results/repro-rung1/queued-input-retention`: `inputs.json`,
`control.json`, `loss.json`, `comparison.json`, baseline/focused test logs and the
archived disposable replay recipe. The first replay fixture's Python reader
encountered `types.so` shadowing in its tool directory; its shebang was corrected
to `python -I`, with that fixture fault retained separately. No production Python
entrypoint change was needed. Input and byte digests are provenance in these
validation records, not download or production acceptance gates.

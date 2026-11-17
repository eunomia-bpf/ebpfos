# The ancestor-identity fix is inside census 934, checked from the tree

KOPS pushed source `3f6f716db1` (ancestor inline activation identity + exact
zero-offset embedded subobject match). The question was whether the running
census consumes it, since `HEAD` alone does not say what a build read.

## Evidence, all from files the census wrote

| Fact | Value |
|---|---|
| `src/index.json` mtime | 18:58:06 (after `3f6f`) |
| `extract_units` result in job 934's log | `{"units": 31693, "changed": 1, "removed": 0}` |
| the one changed unit | `src/0_4449.bc`, mtime 18:52:03 |
| which function that unit is | `src/index.json` id 7931, `function: "add_tracer_options"`, `name: "0_4449"` |
| `units/0_4449/source.bc` | symlink to `../../src/0_4449.bc`, so it reads the 18:52 file |
| `units/0_4449/lowered.bc` | re-lowered 19:11:41, 631,112 B |
| `units/0_4449/result.json` | `{"stage": "compiled"}` |

The single changed unit is exactly the caller KOPS's fix targets.

## The new debug info survives lowering

`llvm-dis-18 units/0_4449/lowered.bc`:

```llvm
define ... @add_tracer_options(ptr noundef %0, ptr %.16.val, ptr %.24.val)
  tail call void @llvm.dbg.value(metadata ptr %.16.val, metadata !3194, metadata !DIExpression())
  tail call void @llvm.dbg.value(metadata ptr %.24.val, metadata !3195, metadata !DIExpression())
  %3 = getelementptr inbounds %struct.tracer, ptr %.16.val, i64 0, i32 17
```

Two typed views with their own `DILocalVariable` (`3194`, `3195`), not
conflated to `null`. `%.16.val` indexes `struct tracer` field 17;
`%.24.val` is the embedded `list_head`. Opening the object at its first
byte is what the second view reads.

## What is stale, and why it does not matter

- `units/0_4449/program.o` is 06:27:55 (old).
- `units/0_4449/logs/{types,refine,stack-records}.gz` are 2026-11-11.

The census loads its own `prepared/` objects, so the stale `program.o` is not
the loaded artifact. Only `lowered.bc` had to be fresh, and it is.

## Consequence

Census 934's seven `add_tracer_options`-class rows carry this projection, so
the next verdict for that class needs no separate focused reprepare. The
projection is present in the bitcode; whether the verifier accepts the
resulting program is the census's answer, not this record's.

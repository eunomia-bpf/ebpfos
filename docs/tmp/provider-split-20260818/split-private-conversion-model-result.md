# Split private-conversion model result

Date: 2026-08-21

## Scope and claim

This slice separates sealed split-v1-to-v2 adapter execution from graph
publication in the bounded `ProviderSplit` model.  It defines the abstraction
functions and deterministic conversion as:

```text
AlphaV1(EncodeV1(bytes)) = bytes
MuV1ToV2(EncodeV1(bytes)) = EncodeV2(bytes)
AlphaV2(MuV1ToV2(source)) = AlphaV1(source)
```

A successful private conversion mutates both fresh target images, verifies the
equation above, and leaves both grants `staged`.  It does not consume the
checkpoint, publish either role, or advance the graph epoch.  Atomic
publication remains a later transition and is not claimed by this slice.

## Rollback and authority boundary

The model has independent failpoints after a partial reader conversion and
after a partial writer conversion.  Each failure destroys the complete target
pair and records one burned pair.  The post-cleanup state has no surviving
target concrete image, a fresh retry pair may be supplied, and the source
checkpoint, active graph, application-visible state, and graph epoch are
unchanged.  The target grants remain exact read-plus-migrate and
append-plus-migrate role capabilities; successful conversion stages them but
does not consume or combine their authority.

The later publication transition requires a verified staged pair (except in
the deliberately invalid publication mutant), consumes both grants and the
checkpoint, and advances the graph epoch exactly once.  Thus conversion is a
graph-stuttering preparation step, not the replacement linearization point.

## Falsifiability and validation

The new false invariant requires a reachable execution that first cleans up
both partial-role failures and then privately converts a fresh pair with exact
Alpha equivalence and an unchanged graph epoch:

```text
PROVIDER_SPLIT_WITNESS_REACHED reader_partial_rollback=1 writer_partial_rollback=1 burned_pairs=2 alpha_exact=1 graph_epoch_unchanged=1 grants_staged=1 2202 states generated, 1313 distinct states found, 634 states left on queue.
```

TLC 2.19 exhaustively checked `AbstractTraceSpec` and all 31 configured
invariants at the canonical two-write, one-call, three-epoch bound:

```text
Model checking completed. No error has been found.
271011 states generated, 119716 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 23.
```

Coverage exercised `RollbackPartialConversion`, `ExecutePrivateConversion`,
and every pre-existing canonical action.  All six reachability witnesses and
all 24 premise-removal mutants passed their expected gates.

## Boundary and next obligation

This is bounded model evidence, not a proof about kernel C, real BPF map
conversion, object-ID lifetime, grant reference counting, or KVM execution.
The next obligation is the smallest runtime correspondence slice: accept the
exact sealed adapter FD and fresh split-v2 target grants, import the synchronized
split-v1 source image into private 2 KiB targets, re-export both targets and
mechanically compare visible bytes/frontier/sequence, and burn the pair on
either partial-role failpoint without changing the active graph or epoch.

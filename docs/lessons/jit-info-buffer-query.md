# Reset info buffer lengths before requesting only JIT bytes

The recorded failure or scope limit shows why reset info buffer lengths before requesting only JIT bytes.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

A first `bpf_obj_get_info_by_fd` query returns translated and JIT lengths. If
that same struct is reused with only a JIT buffer supplied, its nonzero
translated length still requests a copy to the absent translated buffer. The
bootstrap exporter failed that query. A fresh struct with only JIT length and
buffer succeeded and exported the exact 27 bytes. No extra validation rule is
needed; this is API usage in the isolated prototype.

Evidence: failed setup in `results/px3-bootstrap-20261010-01/`; successful
query and KVM execution in `-02/`,
`experiments/proto/bootstrap-precompiled/export.cpp`. Prototype scope remains
in `AGENTS.md`.

## Root cause

The first info query left a translated-length request active without a translated output buffer.

## Options and trade-offs

Reusing structs saves a small amount of code but preserves unwanted in/out fields. A fresh query costs negligible effort and requests only available buffers, keeping exported JIT bytes unchanged. This is API repair, not a verifier change or product speed claim.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Inspect every length/pointer pair before a second info syscall.

## Related lessons

[bootstrap code and loader dependencies](bootstrap-code-and-loader-dependencies.md), [guest output attribution](guest-output-attribution.md).

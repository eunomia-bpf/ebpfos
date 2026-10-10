# A transaction emitter could label a direct control as policy work

A shared transaction helper can execute the correct operations but emit the wrong role when it assumes every call belongs to the policy-view stream. Mixing direct-control and policy samples changes what a comparison describes.

## What happened

The August 1 [portal implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md), Real Preflight Attempt 3 And Closure, records a forward repair giving the single-transaction emitter an explicit stream label so a direct control could not be mislabeled as policy-view evidence. That attempt had already failed all-thread accounting and produced no valid analysis. The repair did not change or promote the closed run 20260801T113049Z-3ee783a; no executed successful misclassification is claimed.

## Root cause

The helper’s output label did not carry the caller’s actual experimental role. The source record identifies the corrective interface, with no quantified prior effect.

## Options and trade-offs

Pass the actual role explicitly and validate expected stream/sample membership, at small reporting effort. Separate helpers make roles obvious but duplicate the common transaction. Inferring roles from path spelling or call order is brittle and can confuse logical aliases. This repair preserves actual Linux operations and leaves stock admission unchanged; correct labels do not repair the failed resource accounting or establish speed.

## Decision and rule location

The historical emitter preserved its caller’s stream. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own distinctions between measured mechanism, direct controls and derived claims.

## Notice it early

Run one transaction in every role and inspect its raw label. Reconcile stream identity and sample IDs before computing paired ratios.

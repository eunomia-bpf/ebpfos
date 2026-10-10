# A published evaluation script contained a test-patch placeholder

Generated evaluation text can look complete while omitting the concrete test patch its correctness oracle needs. Removing that step may yield a useful smoke test while losing the intended fail-to-pass experiment.

## What happened

The July 2 [DockSmith trajectory smoke](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-docksmith-trajectory-smoke-reproduction.md) inspected shard 1 in full: 646 tagged evaluation scripts retained `[CONTENT OF TEST PATCH]`. The selected `00imvj00__mqttrs-7` extracted Dockerfile built and ran 15 decoder plus 14 encoder tests after explicitly removing the unavailable patch step. The report withheld official fail-to-pass and full benchmark credit. Raw: `results/reproduction/2026-07-02-official-workloads/docksmith-trajectory-smoke/extracted_eval_script_with_placeholder.sh`, `smoke_eval_no_test_patch.sh` and `summary.json`.

## Root cause

The public trajectory text omitted a required concrete oracle input. A syntactically runnable substitute could not recover that input; the missing patch is directly documented.

## Options and trade-offs

Obtaining the exact source task/test patch can restore the intended oracle if available, at research and replay effort. A declared base-state smoke checks environment construction cheaply but has narrower meaning. Inventing a patch or omitting it silently changes the correctness contract. None supports stock admission or current kernel/compiler performance.

## Decision and rule location

The report retained original placeholder text alongside the adapted smoke and withheld full reproduction. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual executed contracts.

## Notice it early

Inspect generated scripts for placeholders and trace every required input to a concrete artifact before replay. Keep environment smoke success separate from a real before/after regression oracle.

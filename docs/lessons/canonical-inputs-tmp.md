# Canonical inputs disappeared from /tmp

Canonical compiler and execution inputs cannot depend on temporary storage that disappears during a Workspace restart or cleanup.

## What happened

The 2026-10-03 [pre-cut round record](../history/m2-busybox-set-rounds-before-closure-cut.md) says `677feac1` stopped after 800 compiler cases and before KVM when `/tmp` inputs vanished; two rebuilds differed from the manifest. [The 999-cohort archive](../history/m2-busybox-set-999-cohort.md) preserves the surviving exact image and missing original linked IR. [Two-pipeline recipes](../history/m2-busybox-two-pipeline-recipes.md) separately record an earlier raw trace lost on restart. Later pins live under `/workspaces/canonical/`.

## Root cause

Inference: disposable directories were treated as durable experiment inputs. Rebuilding could produce a different configured artifact and could not recover the exact old measurement.

## Options and trade-offs

Temporary files are cheap and appropriate for disposable derived IR. Copying all canonical assets into every result would resist one deletion but fills shared disk. One durable canonical pin with compact manifests and compressed outputs minimizes space while allowing exact stock and native comparison. Rebuilding is useful for a new baseline, not a retroactive old result. This infrastructure supports P4/P9 without runtime cost.

## Decision and rule location

[Implementation disk/input policy](../implementation.md) forbids canonical copies; [WK protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) reads persistent pins and stores derived results compressed.

## Notice it early

Check durability of original IR, BTF, image and trace before a long run. If an exact input is lost, preserve partial evidence and withhold comparable rerun claims.

## Related lessons

[changed vmlinux](changed-vmlinux.md), [disk pressure](disk-pressure.md), [measurement identity drift](measurement-identity-drift.md).

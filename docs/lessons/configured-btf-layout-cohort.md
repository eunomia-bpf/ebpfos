# An L1 image from another configuration had different source layouts

A convenient existing kernel build can have incompatible object layouts when its configuration differs from the canonical IR cohort. A missing description then reflects the setup rather than the memory model.

## What happened

On 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) retained early typed-memory attempts using a NET-enabled L1 build against the NET-disabled canonical cohort. The final control used identical configuration hashes; earlier missing field descriptions are excluded from model verdicts. [The report](../../tests/typed-kernel-memory/README.md) records canonical native `2d3e88d9f`, candidate base `fa4111f7` plus the diagnostic patch, LLVM 18.1.3 and pahole 1.31. Evidence: failed attempts, configs and corrected identities in `results/u-typed-memory-20261010.tar.gz`.

## Root cause

Configuration is part of the source ABI: enabling features can change members, offsets and reachable BTF definitions. Reusing an image did not preserve that ABI.

## Options and trade-offs

Reuse saves build effort and disk but is valid only for compatible source/layout inputs. Building the isolated control from the canonical config costs time; comparing actual layouts remains necessary where source or L1 changes can affect them. Configuration hashes alone are not a layout proof. This protects the observed P4 mismatch, changes no stock verifier rule and supplies no performance gain. Canonical files remain read in place.

## Decision and rule location

[Design Compilation](../design.md) owns exact configured LTO layouts; [AGENTS.md](../../AGENTS.md) owns actual compiler/image identities. The control corrected its cohort rather than adding a product identity gate.

## Notice it early

The [typed-store retry](../../experiments/u-imports/typed-store-read-facts-20261010.md)
also selected `task_struct.cgroups` from the stock read-safe field list, but
canonical `CONFIG_CGROUPS=n` removes that actual source field. The runner prints
`prerequisite_missing=1`; no program is submitted. Its extractor originally
had only an admission Boolean, which could label this absence as a rejection.
The new CSV explicitly records **not tested**, separately from 39 real verifier
verdicts. Raw serial, configuration and the adjacent CSV retain this finding.

Compare configuration and relevant BTF fields before blaming a missing type or offset on pointer analysis. Keep mismatched-image failures separate from the deciding control.

## Related lessons

[changed vmlinux](changed-vmlinux.md), [measurement identity drift](measurement-identity-drift.md), [debug type recovery](debug-type-recovery.md).

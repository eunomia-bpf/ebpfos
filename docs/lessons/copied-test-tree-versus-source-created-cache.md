# A copied testsuite was mistaken for a Spindle cache

Manually copying a testsuite to local storage does not establish that the source staging system populated or selected those objects. A successful loader can consume ordinary source files while the claimed cache mechanism never runs.

## What happened

The [July 29 Spindle review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-spindle-hpc-staging-plan-review.md), round 1, rejected copying the whole tree to tmpfs. Spindle uses generated cache names and its own population protocol. Revision 2 required original-to-local first-party mappings under --noclean=yes and --strip=no, distinct tmpfs object identities and exact source/cache bytes. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-spindle-hpc-staging-implementation.md) retained the failed three guest preflights; no completed namei staging condition resulted. This is a rejected experiment design, not executed source-cache evidence.

## Root cause

The proposed fixture reproduced local placement but replaced the very source population step being claimed and left source fallback available.

## Options and trade-offs

Consume the real source-created cache objects, with source-build/log and object-lifetime effort. A manual copy is a useful separately labeled loader diagnostic but cannot establish source staging or distribution. Eliminating fallback with a focused withdrawal control can test selection causality without hiding unrelated source dependencies. Today’s compiler preserves Linux source and actual owner operations; stock safety does not establish source-system engagement. No Spindle scaling or speed result followed.

## Decision and rule location

The historical plan switched to exact Spindle-created objects and bounded its loader slice. [Design Components and Measurement](../design.md), [feature engagement](feature-present-but-unexercised-backend.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own actual work and scope.

## Notice it early

Trace each claimed cache object to the source operation that created it. Keep ordinary source fallback distinguishable from selected-cache success.

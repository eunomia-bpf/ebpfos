# Shared range checking changed the provider oracle’s diagnostic

A negative load test can correctly require the rejection reason as well as errno, yet fail when shared validation reports another program mode's label. The August provider fixture expected a provider-context denial while the generalized check emitted component-context wording. [Repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/ab780f88400048b15f3154a22efb184c12e8f615), [whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/75ca5307a3d8286ff2e2c1c603a55c45dda1b14b/cmd/ebpfos-provider-verifier-test.c).

## What happened

On 2026-08-22 [ab780f88](https://github.com/eunomia-bpf/ebpfos-linux/commit/ab780f88400048b15f3154a22efb184c12e8f615), pinned by parent [a2b8d493](https://github.com/eunomia-bpf/ebpfos/commit/a2b8d49316f1dddc89ec3a62f8006d5f316d5fb1), selected the denial wording using `ebpfos_provider`. Providers again receive “provider context range”; other components retain “component context range”. The complete eight-line change modifies logging only and still returns EACCES.

The [whole provider fixture](https://github.com/eunomia-bpf/ebpfos/blob/75ca5307a3d8286ff2e2c1c603a55c45dda1b14b/cmd/ebpfos-provider-verifier-test.c) uses a sleepable SYSCALL provider and checks the provider message for input-store, reserved-load and variable-cross-region negatives. Its failure helper requires both errno and the wanted substring. Thus the old component wording could fail this oracle despite the right errno; that consequence is inferred from source, not an independently recovered failed guest. The small pin commit retains no raw path or execution report for the wording repair. Neither stock admission nor complete provider execution is claimed.

## Root cause

The shared range-denial check's diagnostic lost the distinction still present in its caller's mode and the existing test. A logging regression was consequently capable of looking like a wrong safety rejection. The unchanged EACCES path establishes that this repair did not relax the range policy. [Complete patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/ab780f88400048b15f3154a22efb184c12e8f615).

## Options and trade-offs

Keeping mode-specific text preserves the existing oracle with a small logging branch. Adopting one generic range-denial message and updating both modes' fixtures could also preserve the reason at coordinated test effort. Checking errno alone is simpler but can accept a rejection from another setup or policy stage. Pinning every incidental word makes tests brittle; retaining a stable reason substring plus errno is the narrower existing choice. These options change no Linux result, verifier budget or runtime performance; the old provider/component policies themselves are retired. [Mode branch](https://github.com/eunomia-bpf/ebpfos-linux/commit/ab780f88400048b15f3154a22efb184c12e8f615), [negative-load helper](https://github.com/eunomia-bpf/ebpfos/blob/75ca5307a3d8286ff2e2c1c603a55c45dda1b14b/cmd/ebpfos-provider-verifier-test.c).

## Decision and rule location

The historical implementation restored provider-specific wording while preserving component wording. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest raw failures; [Design Verification/Measurement](../../docs/design.md) requires actual stock outcomes and discriminating tests. This does not create a current product dependency on August's private provider flags or exact diagnostic strings. [Repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/ab780f88400048b15f3154a22efb184c12e8f615).

## Notice it early

When generalizing a shared check, compare its diagnostic with every existing mode's negative oracle. Preserve errno and reason separately before treating a wording failure as admission movement. Keep source-predicted failure distinct from an executed guest failure. The three context negatives and actual failure helper provide the concrete review cases here. [Whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/75ca5307a3d8286ff2e2c1c603a55c45dda1b14b/cmd/ebpfos-provider-verifier-test.c).

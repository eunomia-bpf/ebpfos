# A read-only-after-init value still lacked a verifier range

An object’s post-initialization immutability does not tell the verifier its value, and substituting a constant does not automatically make all of its address uses legal.

## What happened

On 2026-09-20 [commit 52ff0340](https://github.com/eunomia-bpf/ebpfos/commit/52ff0340) traced one million processed instructions to pcpu_free_slot, a four-byte ro_after_init object with no represented range. Raw: `results/jit-publish-typed-write-priority-65ff-8g-kvm-20260920`. [commit e1b19768](https://github.com/eunomia-bpf/ebpfos/commit/e1b19768) identified page_offset_base as the same lifecycle class but a different consumer: INT32_MIN minus its value exceeded the map-pointer offset limit even as a known immediate. A pointer guard had not constrained that scalar offset.

## Root cause

The request represented a load without its initialization/value relation. The second consumer also used a native address displacement outside the map model’s permitted range, as the contemporary reductions show.

## Options and trade-offs

Materializing a genuine post-init constant can reduce proof work but needs correct lifecycle and consumer semantics. Arbitrary clipping may admit the access while changing Linux addresses. A source-derived range or faithful typed-object address lowering costs analysis effort and keeps stock rules. Extra guest memory did not remove the observed proof limit; no performance result followed.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits private verifier/execution engines and structure-hiding repairs. [Design P2–P4](../design.md) requires complete, faithful compiled dependencies under stock verification; general compilation remains open.

## Notice it early

Identify who writes the value and when it becomes immutable. Inspect the precise scalar consumed by the failing operation; a bound on its pointer operand is a different fact.

# A shared-kernel pathname view was considered a tenant boundary

Giving a task a different pathname view does not isolate its kernel or mediate every way it can obtain an existing object. A host pathname hook also does not automatically change name resolution inside a guest kernel.

## What happened

The [July 8 FaaS explanation](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/20-通俗解释-FaaS与三重点与BranchFS与agent定位.md) preserves the operator’s question about replacing microVMs without losing safety, and answers that the shared-kernel pathname proposal does not supply that isolation boundary. It lists descriptor transfer and other routes outside ordinary lookup, and narrows the candidate workload to an existing trust domain. The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), FaaS scene, likewise separates guest-kernel and language-runtime workloads from the host pathname hook. These are historical scope arguments, not an executed escape, a complete security proof or a freshly verified survey of cloud products. The [June 26 introduction](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/01-namei_ext-技术系统介绍与背景.md) already declared security isolation outside the mechanism’s scope.

## Root cause

Inference: a workload’s need for separate views was treated as evidence that view selection could replace its stronger trust boundary. The proposed hook controlled one operation in one kernel, rather than all object access and tenant failure paths.

## Options and trade-offs

Keep the existing isolation boundary and use a view mechanism inside it, at integration cost and with its actual kernel location identified. Sharing a kernel within an explicitly existing trust domain may reduce duplicated resources but does not inherit a microVM security claim. Adding complete confinement is a separate design with broader operation coverage and threat-model effort; a name filter alone cannot provide it. Today stock verification checks the admitted kernel program’s stated safety properties, while Linux permissions and userspace isolation remain compiled OS behavior. Neither a view count nor stock acceptance establishes host/guest or cross-tenant isolation; no matched performance result was recorded here.

## Decision and rule location

The historical proposal declined replacement of an untrusted-tenant microVM boundary; the hook was later retired. [Design P3/P4/P7 and What is proven](../../docs/design.md) owns the current proof scopes, and [AGENTS.md Safety invariant](../../AGENTS.md) owns honest bounded claims. Any new tenant-isolation proposal needs its own evidence; it is not a current completion claim.

## Notice it early

Name the kernel that performs lookup, the trust domain and the routes to already-open objects. Ask which isolation property would be lost if the existing boundary disappeared before comparing setup cost.

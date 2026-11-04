# A short API list omitted Linux reference protocols

A census limited to familiar refcount names misses Linux file, page/folio and namespace protocols. Conversely, an atomic counter operation alone does not establish an acquired reference or its lifetime.

## What happened

On 2026-10-06, 954a6f43 checked the original header definitions and added file_ref_*, __file_ref_*, page/folio and namespace reference/active-reference families. Own-body reference candidates rose from 113 to 131 and native reference-effect candidates from 25 to 66; 55 root idiom sets changed. Examples include __file_ref_put, __ns_ref_active_get/put, folios_put_refs and try_grab_folio. Thirty-three fixtures passed; the 339/367 first-failure association and recorded guest outcomes stayed unchanged. Raw: `results/m2-idiom-reference-families-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-file-pagefolio-and-namespace-reference-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/954a6f43).

## Root cause

The API-family inventory was incomplete. Name-based candidates also describe reads, initialization and failed conditional gets, which are weaker facts than successful acquisition and ownership. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-file-pagefolio-and-namespace-reference-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/954a6f43).

## Options and trade-offs

A short name list is cheap but undercounts protocols. Marking all atomics as references produces false positives and invented lifetime. Checking actual family definitions gives useful descriptive coverage with ongoing maintenance; complete counter/control-flow and destructor analysis costs more. Today’s [reference design](../history/idioms/reference-counts.md) preserves saturation, last-put cleanup, failure and synchronization; stock acquired-reference identities still require genuine producer contracts. No measured performance gain followed. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-file-pagefolio-and-namespace-reference-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/954a6f43).

## Decision and rule location

The measurement included the confirmed families while ordinary atomic counters remained excluded. [Design idiom lowering](../../docs/design.md) and the reference design require actual successful get/put and full destruction closures, with no native reference service left behind. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-file-pagefolio-and-namespace-reference-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/954a6f43).

## Notice it early

Include file, folio and namespace positive cases and ordinary atomic counters as negative cases. Distinguish candidate API presence, successful acquisition and last-put behavior before claiming a stock lifetime proof. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-file-pagefolio-and-namespace-reference-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/954a6f43).

# A hardlink saved file data but still added archive bytes

Sharing one executable extent does not make every pathname free to encode. The September BusyBox fixture change correctly shared BusyBox data across hardlinks, but its commit described a zero-data `newc` entry as adding no archive bytes. The serializer still emits an entry header, name and alignment padding; memory budgeting must distinguish shared file payload from the complete placed image. [September 19 claim and change](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813).

## What happened

On 2026-09-19 [e7ff380e](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813) added `/bin/echo` as another hardlink to BusyBox. Its full body says the zero-length `newc` entry adds no archive bytes and reports an image of 24,631,296 bytes within a 25,165,824-byte reservation. The [complete patch](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813) increases the fixture's records from 12 to 13 and files from 8 to 9 while keeping `data_bytes` as one BusyBox payload plus the small text files. The [whole corrected host test](https://github.com/eunomia-bpf/ebpfos/blob/f81a91497bc84d11a0e6ca48c6bc8f6aac1e2db1/tests/target-immutable-ramfs/test_target_immutable_ramfs.py) checks shared image extents, six hardlink names and zero data for alias entries. The data sharing is real source/test evidence; it does not validate the archive-size claim.

**Source arithmetic inference, not an archive regeneration:** the retained [`newc_entry()` serializer](https://github.com/eunomia-bpf/ebpfos/blob/e7ff380e96a3f77265512a9338c308eb6ebbb813/tools/component-gen/target_successor_runtime.py) emits six magic bytes, thirteen eight-byte hexadecimal fields, then the NUL-terminated name and padding to four-byte alignment. `bin/echo` therefore adds `110 + 9` bytes rounded to **120 bytes**, despite having zero data. Fixed-width hardlink-count fields change their values without changing their encoded length. No image, archive or canonical input was copied or regenerated in this audit; the original repair identifies no raw result path establishing an overrun or a compiled BusyBox run. [Serializer and recorded claim](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813).

The separate September 23 [reservation repair](https://github.com/eunomia-bpf/ebpfos/commit/a448468246521d66c7474038e86524da65c53b30) derives capacity from the actual runtime image length rather than the old 24 MiB literal. It addresses the placed image's capacity, not a proof that an archive entry occupies zero bytes; [the existing reservation lesson](fixed-boot-reservation-versus-generated-image.md) retains that repair's unexecuted scope.

## Root cause

Inference from the [count assertions and encoder](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813): savings in deduplicated executable data were described as savings in the whole serialized archive. The immutable payload, per-path records, initramfs encoding and final runtime image are different byte quantities. Nothing here establishes that the reported reservation was actually exceeded.

## Options and trade-offs

Hardlinking applets avoids copying the large executable and preserves normal Linux pathname behavior at small metadata cost. Duplicating file content is simpler but consumes much more memory. Explicit `busybox <applet>` calls need fewer paths where that invocation is the intended workload, but substituting them for a declared shell/path operation changes what is tested. Budgeting actual serialized and final placed byte lengths takes little orchestration effort and preserves the complete input; counting only payload can miss overhead. These choices change fixture memory and setup cost, not stock verifier rules, and supply no measured execution-speed gain. Today's compiler boot must retain all required code/data rather than the retired image-builder assumptions. [Historical encoder/fixture](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813), [Design Bootstrap and P4](../../docs/design.md).

## Decision and rule location

The historical fixture retains hardlinks; the no-archive-bytes statement is corrected here by explicit source arithmetic. No historical overflow is claimed, and the exact reported final-image measurement is not independently reproduced. [Design Bootstrap](../../docs/design.md) owns complete boot inputs, [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns actual run claims, and [the fixed-reservation lesson](fixed-boot-reservation-versus-generated-image.md) records the actual capacity calculation. Full compiled boot remains **open** in [implementation.md](../../docs/implementation.md).

## Notice it early

When adding an alias, report shared payload bytes, added encoded records and the final image length separately. Inspect the header/name alignment even when data length is zero; compare the actual placed image with its reservation. The 120-byte calculation above is an inspected encoding result, not a newly executed archive test. [Exact serializer](https://github.com/eunomia-bpf/ebpfos/blob/e7ff380e96a3f77265512a9338c308eb6ebbb813/tools/component-gen/target_successor_runtime.py).

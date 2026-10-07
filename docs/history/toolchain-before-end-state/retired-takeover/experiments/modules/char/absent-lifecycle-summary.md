# Missing-binding file poll and release (2026-10-02)

The generic `file_operations` route previously handled an absent provider for
read/write/llseek but not poll or release. A clean KVM baseline on kernel
`0c56cb5d2` reproduced both faults: an empty eventfd returned poll mask 8
(`EPOLLERR`) instead of native mask 4 (`POLLOUT`), with zero native route
entries; a kprobe on `eventfd_release` recorded zero calls when the routed FD
closed in component mode without a binding. Raw:
`results/m3-fops-absent-20261002/baseline-3/guest.log`.

Kernel `f368cbacc` retries poll and release natively only when dispatch
reports a missing binding before provider entry. A clean 4-vCPU KVM run on
7.1.8-00230-gf368cbacc312 reported poll mask 4, one native route entry,
and one traced `eventfd_release` call. The existing eventfd native-route
oracle passed. The unchanged-source `drivers/char/mem.c` provider, rebuilt
with Clang 18.1.3 and the current kernel BTF, passed the stock verifier and
live null/zero/full takeover oracle, including the 64 KiB zero read. Raw
guest logs are under `results/m3-fops-absent-20261002/` in `fixed-clean`,
`eventfd-native-clean`, and `char-source-clean`.

An older generated char package failed the current stock verifier because
its numeric effect IDs differed from the current BTF: the first ID moved
from 61392 to 61399. The rebuilt package passed. This failure is preserved
under `results/m3-fops-absent-20261002/char-generated-clean/`; it is not
counted as a successful run. Cost: zero new effects, zero arch headers, zero
driver implementation lines; 12 added and 2 removed generic route lines.

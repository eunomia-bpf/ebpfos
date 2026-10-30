# Network rung native input control

## Question

Does the shared network fragment enable the requested network features,
including Unix sockets, and retain native BusyBox and virtio behavior?
This control prepares the native input; it does not complete the AOT rung.

## Setup

The supplied network image boots in KVM with virtio-net and TCP available,
but its saved config disables `CONFIG_UNIX` and `/proc/net/unix` is absent.
The shared `tools/aot/rung.py` composes tinyconfig, the existing BusyBox and
AOT fragments, and `configs/aot-network.config`. The network fragment requests
NET, INET, UNIX, NETDEVICES, NET_CORE and VIRTIO_NET explicitly. The focused
unit uses real kernel Kconfig for both minimal and network variants.

The normal `tools/aot/build.py` reuses IMAGE's sole build directory and captures
the corrected native image, native object, optimized IR and configured non-LTO
modules together under `/workspaces/IMAGE-inputs/02-network`. It uses the same
retained Linux 7.1.8 source and pahole tool as rung1; this is not a clean pinned
source snapshot. An initial build launch was stopped to select that retained
pahole explicitly, before the completed capture. Both logs remain.

The shared guest and workload-script helpers run the static host BusyBox in
KVM with virtio console, block and network devices. BusyBox and block-device
stdout and stderr are compared with the saved rung1 native baseline. The
network workload checks the driver, serves an HTTP request over loopback TCP,
and delivers a logger message through syslogd's Unix socket. Config, exact
workloads, raw paths and capture inputs are in `config.json`.

## Results

| Control | Result |
| --- | --- |
| Earlier supplied network native boot | BusyBox and virtio-net/TCP work; Unix sockets missing |
| Real Kconfig unit | Minimal stays without networking; network fragment enables requested features |
| Corrected native capture | Matching image, object and source inputs retained |
| Corrected native KVM BusyBox and virtio | Both output streams match saved native baseline |
| Corrected native KVM network | Virtio-net binds; TCP request and Unix socket log delivery succeed |

## Limits

This is a native boot-input control. No AOT rung2 execution, verifier admission
or coverage result is claimed. MEASURE owns compilation and build-time
verification for every rung. Full-source rung1 AOT boot comparison remains
open; AOT boot comparisons stay in rung order. The corrected network input is
separate from MEASURE's earlier incomplete snapshot, whose evidence remains.
The shared work directory now contains network config and headers; later rung1
links must request their saved minimal config, as the existing build supports.

## Conclusion

The reusable network fragment supplies the missing Unix-socket request and
passes focused unit and KVM controls. The matching corrected native source
capture is available for subsequent compilation, verification and AOT linking.

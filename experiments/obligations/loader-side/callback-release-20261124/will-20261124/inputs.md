# will execution inputs and preparation

Coordinator06:50 authorizes will to execute the USECASE sequence while
phobos is offline. One checkout/kernel/image/base remains; the coordinator
owns restoration and raw/04-isolation-restored.marker. No image compile.
Jobs below use the existing runners and original settings.

Available preparation, before the marker:

- Native producer2470 runtime package: restored from the three tracked
  native-runtime-inputs-2470 tar parts into
  /workspaces/store/trees/edit-loop-native/raw/ext4-native-runtime-inputs-2470.
  Job1254 reads2442 members,842 entries,1687 mapped inputs, missing0.
- AOT2395 runtime package: restored from the tracked aa/ab/ac parts into
  /workspaces/store/trees/edit-loop-native/raw/ext4-aot-runtime-inputs-2395.
  Job1257 reads2442 members,842 entries,1687 mapped inputs, missing0.
- Workload data disk: existing tools.kvm_guest.data_disk assembler,
  /workspaces/store/trees/edit-loop-native/raw/will-run-preparation-20261124/userland-data/workload-data.ext4.
  Job1256 copies4275 installed payload files and424 tracked libbpf/tools
  source files, invokes mke2fs only, and compiles nothing.1255 first failed
  because dpkg-query -W succeeded for a removed gdb package; the existing
  selector now checks db:Status-Status and1256 succeeds. Raw failure retained.

Each real runner also reads these inputs; keep their provenance separate:

| Input | Intended source / current state |
|---|---|
|Native and AOT kernel executable/vmlinux, current BTF|Restored final c642 set under this tree's inputs; marker not present at this preparation step|
|build, src, units, linked compiler metadata|Coordinator-restored set, used by existing A/B producer after restoration; no image build requested|
|BusyBox, QEMU, cpio, strace, Python runtime and ELF dependencies|Installed will tools; /dev/kvm and qemu-system-x86_64 available|
|image-link, libcomponent.so, exporter/bpftool and producer host binaries|Existing shared toolchain/build, must match restored c642 API; will's current libcomponent.so has no rt_kernel_rule_query_program symbol, so it is not yet sufficient for the handed-off segment controller. Matching prebuilt tools or their existing host-only build is required; no kernel/image target|
|Static nginx/Redis/wrk and PostgreSQL bundle, pg-share/pg-lib/amcheck|Original /workspaces/store/apps/static is absent on will; not included in the Git ext4 runtime transports. Need the original preserved application payload or the existing once-built application preparation, with versions recorded; do not call missing binaries a guest result|
|Map-create Native register-ABI and AOT syscall packages|Original raw/case4-map-create-register-abi-20261123/native and raw/case4-map-create-syscall-20261123/aot are not present. Their actual runtime inputs or existing component preparation are needed before those runners|
|ext4 writable service data device|Original inputs/workloads/e4/disk.raw not present in current inputs; restore it or assemble the same service data volume through existing preparation. Newly assembled compiler/userland disk is separate data, not a boot base|
|ROS2 Kilted libraries/tools, Python packages and system ELF closure|Original application bundle absent; package/version inventory is tracked at experiments/perf/realtime/ros2-packages.json. Need preserved payload or existing package extraction, without changing timed settings|
|Case3 loop component runtime plan/objects|Original raw/final-real-components/loop/candidate not present;2405 metadata/files/entries are in Git, but their referenced runtime objects are not transported. Restored compiled inputs plus existing component preparation can supply it|
|A/B high-frequency components|Tracked sources and existing producer/run code are ready. Produce once per label after restored build/units are available; image compile0, component compile reported separately|

Direct read-only um760 SSH from will currently returns255/TCP22 timeout;
the coordinator's working restore transport remains separate. This file
records missing payloads so they can be included in that transfer, not a
request to the operator or an approval step. Preparation continues on inputs
already available. No placeholder, old-source image or replacement kernel is
introduced for an absent input.

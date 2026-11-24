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
|image-link, libcomponent.so, exporter/bpftool and producer host binaries|Existing shared toolchain/build, must match restored c642 API; job1258 rebuilt only the existing libcomponent.so and image-link host targets; rt_kernel_rule_query_program is now exported. Host compilation is nonzero; image CC/LD/AR is0/0/0|
|Static nginx/Redis/wrk and PostgreSQL bundle, pg-share/pg-lib/amcheck|Job1263 prepared all six applications successfully in the one shared /workspaces/store/apps/static using nginx1.27.0, Redis7.2.5, wrk4.2.0 and PostgreSQL16.4; applications.json records sizes. PG helpers/share/lib are present. This is workload compilation, with image CC/LD/AR0/0/0|
|Map-create Native register-ABI and AOT syscall packages|Original raw/case4-map-create-register-abi-20261123/native and raw/case4-map-create-syscall-20261123/aot are not present. Their actual runtime inputs or existing component preparation are needed before those runners|
|ext4 writable service data device|Existing runtime/measure/Makefile gives the original320MiB ext4 volume with256MiB payload. Job1266 prepared that same fixture in raw/will-run-preparation-20261124/service-data/e4; pass the existing runner disk option; do not write into incoming coordinator inputs. The compiler/userland disk is separate data, not a boot base|
|ROS2 Kilted libraries/tools, Python packages and system ELF closure|Original application bundle absent; package/version inventory is tracked at experiments/perf/realtime/ros2-packages.json. Jobs1264/1265 attempted data-only extraction. HTTPS endpoint failed certificate hostname validation; recorded HTTP transport supplies the catalog, but all five exact recorded versions are absent. The original payload or its exact public package files are still needed; no different version is substituted and no timed setting changes|
|Case3 loop component runtime plan/objects|Original raw/final-real-components/loop/candidate not present;2405 metadata/files/entries are in Git, but their referenced runtime objects are not transported. Restored compiled inputs plus existing component preparation can supply it|
|A/B high-frequency components|Tracked sources and existing producer/run code are ready. Produce once per label after restored build/units are available; image compile0, component compile reported separately|

Direct read-only um760 SSH from will currently returns255/TCP22 timeout;
the coordinator's working restore transport remains separate. This file
records missing payloads so they can be included in that transfer, not a
request to the operator or an approval step. Preparation continues on inputs
already available. No placeholder, old-source image or replacement kernel is
introduced for an absent input.

Additional realtime tools: stress-ng0.17.06 built in1270; cyclictest2.11 first failed in1270 on missing numa.h, then succeeded in1272 after host libnuma-dev2.0.18-1build1 was installed by1271. Applications.json now records eight successful applications/tools. These are userland builds, image CC/LD/AR0/0/0; ROS2 exact packages remain absent.

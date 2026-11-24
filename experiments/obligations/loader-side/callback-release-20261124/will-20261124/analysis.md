# will retirement, realtime and high-frequency preparation

This preparation answers RQ2/RQ4/RQ5 for retirement, RQ7 for case study3 and
RQ4 for item8. Coordinator06:50 moves USECASE execution to will while phobos
is offline;08:02 inserts item24 (RQ2/RQ5) after both retirement regressions.
The question is whether the existing frozen-image experiments can run here
with their actual component bytes, retained callback owners and original
settings. The host preparation itself establishes no guest execution result.

## Native runtime qualification after the inputs marker

Job1287/trial1795512897678669068 prepares the existing mapper/capture with
647 files and BTF offsets;1288/trial1795512905116110225 actually boots the
restored Native kernel in KVM (2048MiB/4vCPU), return0, tsc before and after.
The captured version is Linux7.1.8+, Clang18.1.3/LLD18.1.3. No component,
new code or holder version is loaded. This is the first runtime preparation
phase for RQ2/RQ4/RQ5, not a completed retirement regression.

The713 capture records include701 successful reads and12 ENOENT bpftool
commands. Native BTF gives ext4_inode_info.vfs_inode224,
i_rsv_conversion_work952, work_struct.func24 and bpf_prog.bpf_func72;
the callback slot is752 bytes after the returned VFS inode pointer.
All10 release probe registrations (five location-only controls plus five
argument probes) returnEINVAL; both queue/execute callback probes do too.
Six requested symbols exist exactly in retained kallsyms; process_one_work
has no exact spelling there. These observations do not establish the full
reason for every rejection, and no frozen kernel/probe setting is changed.
There are no loaded private callback addresses in this boot; missing joins
and unavailable release events remain open, never a zero-dispatch result.

native-preflight/ retains the full guest archive/serial, capture index,
registration JSON and compact result rows. Original raw output remains in
results/retirement-will-preflight-20261124. CC/LD/AR0/0/0. Full Native then
AOT regression still needs the exact map_create runtime package and restored
capture binary named in runtime-input-handoff.md; producer work waits for
the full marker. No timed benchmark, publication or2472 trigger is counted.

## Actual Native program-FD holder control

After the original bpftool arrived with the build/src restoration,1296/
trial1795515008742017912 prepares only metadata for the existing frozen
inputs/prepared map_create object. Its table-only request is preserved;
no body, IR, component or image is generated.1297/trial1795515014953787628
boots Native and actually calls the existing segment controller retain_version
through a thin guest control. Kernel, library, loader and holder semantics
are unchanged. The metadata is separate from the missing one-case-fixed
map_create package needed by the full regression.

The control passes: original image-link and its direct child have exited,
the independent holder is alive, the program is resident, and its only
nonstdio FD is the acquired program FD3 with fdinfo program_id6. The
post-loader bpftool inventory independently names that holder for ID6.
One trusted program was loaded; the loader created an empty entry link
(publication_attempted=true), with0 text entries and0 operation tables
published/restored. It replaced no code and never called this map_create
body. The result therefore establishes real FD acquisition/inheritance and
code residency after original-owner exit, not a normal verifier result,
an842-program holder stress result or an ext4 callback regression.

The control reports9,042 bytes_jited,8,192 bytes_memlock and15,998,976B
holder RSS separately. The RSS includes runtime/shared pages, and these
fields are not summed into a physical retention increment. The holder stays
alive through this guest's forced shutdown; no early object teardown/release
is attempted. Native-fd-control/ retains all actual outputs and compact
results. Both jobs return0, CC/LD/AR0/0/0; no new component or image is built.
The full Native old-inode/rsv-work regression still needs the fixed map_create
runtime bytes. A build/src marker alone is not the full producer marker;
the shared kernel checkout remains unchanged as instructed.

## Setup

There is one checkout/kernel/build/image/base. The coordinator restores the
c642 final isolation set into the shared edit-loop-native tree and owns its
04-isolation-restored.marker. At the initial preparation cutoff the marker and
Native/AOT bzImage/vmlinux were absent. KVM/QEMU and installed host tools are
available. Run-plan.json records Native retirement, AOT retirement, normal
whole-package verification/verified-tier execution, case3 alone and item8
in that order. Component-preparation.json reuses existing producer commands
only after the restored set arrives. Inputs.md names every runner input,
its source and each still missing artifact.

09:27 continuation: the alternative inputs-restored marker records completion
at09:22:26. Both frozen boot images and vmlinux files now exist; Native
retirement takes priority over further host research. The marker explicitly
says build/src/units follow. The Native prerequisite map_create package is
still absent, as are build/kernel/bpf/.syscall.o.cmd, units/compilation.json,
src and build/tools/bpf/bpftool/bpftool. Those are the exact remaining inputs
of the already prepared producer/capture commands. No guest was submitted
with those files missing and no known-invalid substitute was run. The current
shared kernel HEADa8b5 differs from frozen c642 in eight files including
bpf.h; it is foreign work and remains untouched. Reuse the retained frozen
map_create runtime/Source input instead of recapturing a new frozen frontend
from those changed headers. No kernel/image build is requested.

| Preparation | Actual result |
|---|---|
|Native Git transport1254|2442 members,842 entries,1687 mapped files,missing0|
|AOT Git transport1257|2442 members,842 entries,1687 mapped files,missing0|
|Userland data1256|4GiB ext4;4275 installed files and424 tracked libbpf/tools files; no compile|
|Service data1266|Original320MiB ext4/256MiB payload; existing Makefile data-only target succeeds|
|Host APIs1258|Existing libcomponent/image-link targets succeed; query_program exported|
|Application1263|Six original-version application targets succeed, PG helpers/share/lib included|
|Realtime tools1270/1272|stress-ng0.17.06 and cyclictest2.11 succeed; earlier missing-numa failure retained|
|ROS2 original packages1265|Five exact pinned root versions absent from current catalog; original direct URLs404|
|Callback/tier host controls1279|145/145 pass; no guest safety or verifier share inferred|

Jobs1255,1264,1265,1270 and host controls1275/1276 retain their original
failures.1255 exposed a removed-config dpkg package mistaken for installed;
the installed-state selection was corrected and1256 succeeds.1264 could not
use the HTTPS ROS catalog;1265 used the recorded HTTP transport but could
not find the exact versions.1270 missed numa.h; installed host-only
libnuma-dev2.0.18-1build1 enabled1272.1275/1276 hit the10s host child wait
while testing100 fdatasync calls during restoration; the focused host check
uses one round of ten kept inodes/writes. The guest keeps its ten rounds,
100 I/O triggers,11x30s segments and ten policy updates.

The program-reference holder survives original controller/image-link exit.
The optional callback witness creates ten files under the upstream policy,
keeps their descriptors through rollback and writes only after that original
loader has exited. Its100 writes are triggers, not100 callback executions.
Existing BTF/JIT/proc/tracefs observations attempt the inode/work/private
callback and held-FD joins; failed probes, lost records and missing joins
remain explicit. Qualifying post-rollback callbacks and released-text dispatch
counts require the actual guest, as do new retained-memory measurements.

## Remaining inputs and next execution

Restore supplies boot executables, image BTF, build/src/units, prepared
entries, exporter and bpftool. Native/AOT map_create packages and loop/A-B
runtime objects still need their actual retained payload or the specified
existing component producer. Virtio-net normal verification still needs its
runtime ELF package. The current public ROS repository no longer supplies
the five recorded exact root versions; the original archived application
payload is needed for unchanged case3 arms. These are input gaps, not failed
kernel experiments. The known692 final upstream ext4 IR files remain absent;
runtime ELF transport does not complete their escape census.

All image CC/LD/AR counts are0/0/0. Host/workload compilation is nonzero and
recorded separately in preparation-results.json and application manifests.
No kernel/Native/image build, pipeline integration, paper change or timing
setting change occurred. The next guest is the Native retirement regression,
with the existing map_create prerequisite, after restored.marker. Case3
paired timing runs alone in will's queue.

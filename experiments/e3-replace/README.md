# E3 live replacement

`oracle.c` supplies the application side of the E3 test. It forks a stock
BusyBox `sh`, which keeps the data pipe's write FD 3 and read FD 7 open while
writing 30,000 numbered records.
The parent reads every byte, checks sequence and CRC32, and at three checkpoints
checks the BusyBox PID, FD number, inode and open file description (`kcmp`). The
writer continues trying to write while the parent is stopped for each cutover.

Run the **baseline fixture** with

```sh
experiments/e3-replace/run-kvm.sh /path/to/bzImage baseline
```

Run the generated `file_operations` route in Linux mode with

```sh
experiments/e3-replace/run-kvm.sh /path/to/bzImage routed-linux
```

The route is attached to both pipe ends before BusyBox is forked. This mode
checks the same stream and object identity, queries the route's Linux entry
counters, then detaches after BusyBox exits. It does not publish a BPF provider.

The script boots four KVM vCPUs with 1 GiB of RAM and stores its initramfs,
console, exit code and hashes under `results/e3-<timestamp>/`. `--driver` in the
oracle invokes an external cutover executable at each checkpoint with arguments
`STAGE BUSYBOX_PID WRITE_FD READ_FD PARENT_READ_FD PARENT_WRITE_FD INODE`.
The parent FDs are inherited by the driver and share the BusyBox OFDs. The KVM
script accepts `driver PATH` and copies
that executable into the guest. A stream pass with a driver alone does **not**
prove replacement: the driver must report real provider identities, epoch,
state migration and retired implementation entry counters for each stage.

## Current evidence

- Host fixture: 30,000 records, CRC32 `f8225997`, all three identity checks
  pass. This checks the fixture only.
- Real 4-vCPU KVM diagnostic on an older image: `results/e3-20261001T074022Z/`
  failed before the oracle (`/proc` absent and futex unavailable). The revised
  unthreaded fixture reached its first checkpoint in
  `results/e3-20261001T074221Z/`, but that image lacks procfs; this is not an
  E3 result.
- Building the current pinned kernel through `scripts/build-kernel-image.sh`
  stopped at `admission provenance does not cover the exact public file set`;
  raw output: `results/e3-kernel-20261001/build.log`. The admission profile
  directory is outside this lane's owned paths and contains credential files.
- Lane K's direct substrate image passes the 4-vCPU KVM baseline fixture:
  `results/e3-20261001T075311Z/` contains 30,000 ordered records, CRC32
  `f8225997`, and unchanged PID/FD/OFD/inode. This still has no cutover.
- The two-ended BusyBox fixture also passes on K's image:
  `results/e3-20261001T080714Z/` verifies both data FDs' OFD and inode
  identity through the full 30,000-record stream.
- The BTF read-only pipe ring probe loads and attaches as a kprobe on that
  guest's stock verifier: `results/e3-20261001T075939Z/`. It observed
  `head=1 tail=0 ring=16 readers=1 writers=1 first_len=1`. It exports only
  metadata; payload bytes and a quiesced snapshot remain to implement.
- A quiesced one-byte fixture now combines BTF ring metadata with a `tee`
  snapshot of ordered bytes without consuming the Linux pipe:
  `results/e3-20261001T080547Z/`. `tee` copies bytes; the BPF probe does not
  dereference pipe pages. A live cutover still requires a kernel call gate.
- The repaired and extended kernel built with `scripts/build-kernel-image.sh`
  (`results/e3-repair-20261001/routed-build.log`). Its real 4-vCPU KVM routed
  Linux run, `results/e3-20261001T083759Z/`, transferred 30,000 ordered
  BusyBox records with CRC32 `f8225997`, stable PID/FD/OFD/inode, and 30,000
  routed Linux entries for each pipe end. The build occurred while lane R had
  uncommitted effect-service changes in the shared checkout, so the image
  hash in the raw provenance is more precise than the gitlink alone.

The remaining E3 integration is BPF provider publication, live Linux pipe
state import, V2 layout migration and rollback. The generated route and
read-only BTF export have separate KVM evidence; no clean pipe package has
appeared under `components/clean/pipe/` yet. Neither a live cutover nor a
retired-provider entry count has executed.

## Expanded lane contract (coordinator update)

E3 now owns the generic route under `kernel/kernel/ebpfos/` and minimal kernel
include changes. `kernel.config` records the guest features the oracle needs;
lane K's direct build currently has them enabled. `pipe-state.h` is the proposed
abstract byte stream schema for C's clean pipe package. `generate-fops-route.py`
reads the kernel BTF and verifies the `file_operations` contract members share
one function prototype before generating the routed method table.

The metadata probe is run with

```sh
experiments/e3-replace/run-kvm.sh \
  .build/kernel-K-substrate/arch/x86/boot/bzImage export \
  .build/kernel-K-substrate/vmlinux
```

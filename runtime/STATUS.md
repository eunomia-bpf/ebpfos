# Lane R status

- The L1 API in `runtime/include/ebpfos_runtime.h` registers stable handles,
  admits 1..N-program packages, drains calls, transfers opaque state with a
  schema hash, publishes an epoch, and aborts failed migration. `ebpfosctl`
  controls the root. `replace_at` / `publish-at` accept any increasing epoch.
- Live calls use kernel per-handle epoch leases and immutable role bundles;
  the userspace registry is a control mirror. Admission leases referenced
  state maps. The pinned kernel's stock verifier checks providers.
- `make kvm-test` passed 10/10 on real 4-vCPU KVM with the route change,
  Ubuntu clang 18.1.3. Raw: `results/kvm-test-20261003T073848Z/`.
- The stateful toy oracle uses `ebpfos_runtime_replace` with real kernel
  admission, gate and publish ioctls. Two continuous loops completed 3,468
  and 3,297 calls through V1 to V2. V3 import faulted, both abort hooks ran,
  V2 remained live, and final counters matched with zero mixed or lost calls.
  Raw: `results/kvm-test-20261002T204038Z/component-replace/console.log`.
- The two-role KVM guest aborted a second-admission failure at epoch 0, then
  published both roles at epoch 7. An aborted seal requires a fresh program FD.
  Raw: `results/r-two-role-partial-admission-20261002/console.log` and
  `results/kvm-test-20261002T204038Z/component-two-role-runtime/console.log`.
- The CLI two-role guest separately checks `publish-at`. The control guest
  covers six candidate cleanup paths; a committed package is retained if
  resume reports an error. The IRQ stream delivered 393/393 events.
- Direct function routing uses BTF-generated typed stubs, ftrace IP redirection,
  the non-sleepable L1 root, and a draining disable ioctl. Current subset:
  integer arguments and results at most 32 bits; pointer contracts are next.
- Real 4-vCPU KVM: `__accumulate_pelt_segments` admitted with real arguments;
  42 native fallbacks before publish, then 43 compiled calls at epoch 1 with
  no further fallback. BusyBox printed expected output. Raw:
  `results/r-function-route-20261003/live/console.log`.
- Earlier typed-entry census: 163 BPF/56 admitted (+0/+5); see `runtime/fentry-entry-metric.md`.
- Earlier paired metrics: bounded-array +0/+1, entry O2 +3/+9, and dead-entry
  BTF retry +0/+3; details in their `runtime/*-metric.md` files.
- Same-image 999-function set: trailing-zero lowering moved 237/78 to 248/80;
  dynamic memset moves 248/80 to 251 BPF/81 stock admissions (+3/+1).
  Paired four-vCPU KVM raw: `results/r-cttz-20261003/` and
  `results/r-dynamic-memset-20261003/`; details: `runtime/*-metric.md`.
- Generic dual-entry retry moves 251/81 to 251 BPF/82 admissions (+0/+1);
  raw `results/r-dual-pointer-20261003/`, details `runtime/dual-pointer-current.md`.
- Next: unresolved pointer provenance and memory-access rejections.

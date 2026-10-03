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
- Paired matching-image census: syscall 163/51; fentry 160/17; union
  163 BPF/56 verified (+0/+5). Raw: `results/r-fentry-20261003/`;
  details: `runtime/fentry-entry-metric.md`. Fentry was loaded only.
- Full matching-image paired census: 993 selected, 220 BPF compiled in both
  arms, 68 to 69 stock-verifier admissions (+0/+1) from bounded diagnostic
  pointer-array slots. Six real 4-vCPU KVM guests: `results/r-bounded-array-20261003/`;
  details: `runtime/bounded-array-graph-metric.md`. No live BusyBox substitution occurred.
- Entry inlining defaults to O2; paired 993 set: 231→234 BPF, 76→85 (+3/+9).
  Raw: `results/r-entry-optimize-20261003/full/`; details: `runtime/entry-optimize-metric.md`.
- External-BTF retry on 993 functions: 235/85 → 235/88 (+0/+3); raw `results/r-dead-entry-prune-20261003/`, details `runtime/dead-entry-btf-retry-metric.md`.

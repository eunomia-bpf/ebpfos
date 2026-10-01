# Lane R status

- Stable handles route to independent immutable role bundles. Native object
  boundaries use per-call kernel epoch leases, not the userspace mirror.
- Root-only direct publication atomically swaps 1..N admitted roles per handle.
  Quiesce drains old calls before migration; abort resumes the old epoch.
- Admission leases every state map actually used by a provider. The verifier
  uses the stock pinned kernel semantics; legacy policy ioctls are gone.
- The generic IRQ entry uses a per-handle try-lease and holds RCU until exit.
  A 4-vCPU KVM hrtimer saw V1, `-EAGAIN` while quiesced, V2 after publish,
  and V2 after a faulting V3 import. Its continuous run delivered all 395
  generated events after 65 gated retries, with no mixed epochs.
- Real 4-vCPU `make kvm-test`: 7/7 PASS at
  `results/kvm-test-20261001T232900Z/`; build log at
  `results/r-state-seed-20261001/make-kvm-test.log`.
- Active call package generation now emits only the typed ABI descriptor and
  initial state. Targeted call, noop and stateful replace guests passed at
  `results/r-minimal-descriptor-20261001/` on the last built KVM image.
- Two roles from one ELF now publish and route with the same minimal descriptor
  in KVM; raw guest output is `results/r-direct-dispatch-20261001/guest2/`.
- Closure host extraction and the retained `run-kvm.sh package` entry pass
  with direct publication; raw logs: `results/r-closure-retained-20261001/`.
- Deleted unused package/JSON/continuation identity tooling and its old
  closure fixtures; `make component-closure-entrypoints-check` still passes.
- Removed the unused ELF artifact digest/manifest/policy callback path while
  keeping image measurements as optional loader diagnostics;
  `make elf-program-set-check` passes.
- Removed the dead BPF manifest publisher and duplicate load-identity test;
  active call tests now name the eight-byte map seed `provider.state.bin`.
- `ebpfosctl status` reports UAPI fields without rejecting optional features;
  CLI build: `results/r-ctl-status-20261001/build.log`.
- BTF-generated struct_ops candidates for `file_operations` and
  `net_device_ops` do not load (`ENOTSUPP`); L1 remains the recommended route.
  KVM comparison is in `runtime/structops-eval/README.md`.
- `docs/component-model.md` and `docs/design.md` now describe direct
  publication, the state lease, stock verification and kernel-side routing.
- The seven-test suite includes two-role direct publication and refused
  replacement. Next: audit remaining active loader/control-plane code for
  obsolete signed-admission assumptions without changing verifier behavior.

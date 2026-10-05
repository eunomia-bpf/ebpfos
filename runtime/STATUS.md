# Lane R status

- C++ orchestration only; no removed generators or Python source/IR/ELF rewriting.
- Compiler reference: native ABI 778; typed-export snapshot 46662a6d,
  LLVM 18.1.3, same 1,031 pinned cut units: 784 built / 205 codegen /
  40 entry / two lower. All 784 exact objects open with libbpf.
- Added independent `--phase admit` / `load_command`, so admission does not
  depend on a configured substitution runner. Four orchestration tests pass.
- New load runner restores exact compressed ELF outputs, hardlinks them into
  its reused build rootfs, invokes the retained C/libbpf loader, and boots
  q35 / host CPU / four vCPUs / 3 GiB KVM. No attach or component flag.
- Complete standalone run on the canonical f696333e3 image: 784 attempted,
  six stock-verifier admissions; agrees with M2's same-object measurement.
- First failures: 711 resolve (549 missing function BTF, 158 missing variable
  BTF, four extern type mismatch); 67 verifier (42 container offsets,
  five readonly writes, four each incomplete BTF/scalar-pointer/global result,
  two each nullable access/KOperation permission/native kfunc permission,
  one each call ABI/global argument). Missing fault service blocks 546 roots.
- Admitted: arch_cpu_idle_exit, fault_in_kernel_space, irq_fpu_usable,
  ksoftirqd_should_run, rcu_is_cpu_rrupt_from_idle, vruntime_eligible.
- Raw: results/r-unified-stock-load-20261005/first-successful-load.log,
  stock-loads.tsv, verified-load-summary.json, load-summary.json.
  Native control output equal; zero bindings/running/exercised/compiled calls.
  Zero bound-route fallbacks is not a measurement of all native calls.
- Pinned guest reports typed lease absent. S/I integration has since landed
  (kernel de109b8a1; parent 7a71513f); M2 is building its matching image.
  No substitution was attempted through the incompatible old context slot.
- Stopped further retries under the three-distinct-blockers rule:
  1. Debug-exit ioperm unavailable (ENOSYS); first console also shows loader
     permission errors. Raw ...-debug-exit/guest.log.
  2. Copying the dynamic loader without its executable mode (case RC 126).
     Raw ...-loader-mode/guest.log. Preserving modes enabled the complete run.
  3. Later `--phase admit` guest exits QEMU 0 before F_GUEST_END (last case
     13756); raw guest-wire.log/guest-driver.log. Cause not established.
- Exact 784 objects remain archived in .build/r-f696-route/unified/objects.tar.gz;
  transient restored outputs/rootfs/initramfs retired; shared cut inputs kept.
- Movement: compiled 784 -> 784; admission unknown -> six (not a gain over
  M2's six). New unified composed count 0; historical diagnostic 31 unchanged.
- Next: matching-image typed-entry load/publication and native binding for all
  accepted functions.

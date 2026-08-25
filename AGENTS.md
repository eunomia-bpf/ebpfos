# Repository Rules

- eBPFOS is not a collection of `xxx_ext` policy hooks. Its target is a common
  component model that can replace the implementations behind every OS object
  while unmodified applications continue to run.
- The stable object identity and its application-visible abstract state outlive
  any implementation. A replacement must preserve abstract state, not amplify
  authority, and linearize every in-flight operation entirely in one epoch.
- `make kvm-test` is the canonical executable gate. Host compilation, mocks,
  QEMU TCG, and successful attachment without a real operation are diagnostics,
  not completion evidence.
- Kernel sources live in the `kernel` submodule and are pinned to
  `eunomia-bpf/ebpfos-linux`. Do not regenerate a patched kernel during normal
  builds.
- Preserve raw KVM output under `results/`. Missing tools, unavailable KVM,
  verifier failures, guest failures, timeouts, and absent oracles are hard
  failures.
- Claims measure application continuity, state correctness, authority, and the
  covered workload's remaining calls into retired Linux implementations. Hook
  count and source coverage alone are not system replacement evidence.

## Milestone Delivery

- Prioritize irreversible, load-bearing product milestones over micro-proof
  slices. Choose a milestone that removes a demonstrated blocker to sustained
  execution, exact rollback, application continuity, or donor retirement, and
  batch all dependent implementation changes needed to reach it.
- Use focused incremental builds and tests while developing the batch. Do not
  run a fresh full authoritative rebuild for each instruction, portal, field,
  state access, preflight, or other micro-step. Run exactly one fresh
  authoritative source-to-real-4-vCPU-KVM gate after the bundled milestone is
  implementation-complete.
- Documentation, plans, ledgers, marker formatting, repeated negative tests,
  and evidence-only commits are not significant product progress.
- While `execution_ready=0`, do not add another bounded preflight merely to
  lengthen the trace. Every change must directly remove a demonstrated blocker
  to sustained execution, rollback, application continuity, or donor
  retirement.
- Fail closed, but keep verification proportional to the risk and milestone.
  Verification supports implementation; it does not replace it.
- For each validated milestone, commit and push kernel changes first. Then
  commit and push the parent gitlink, code, and evidence together, and continue
  immediately to the next load-bearing milestone.

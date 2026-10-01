# Abandoned paths (recorded 2026-10-01)

Each entry: what was tried, why it was dropped, where the evidence is. Removed
code stays in Git history.

| Path | Why dropped | Evidence |
|---|---|---|
| Successor route: compile the Linux execve closure into one BPF unit and patch bytecode/verifier until accepted (2026-06-12 → 2026-10-01) | Never converged; each fix moved the verifier frontier; BusyBox never ran | [`successor-retrospective.md`](successor-retrospective.md), removed in `6c54c86` |
| Signed admission, program/map measurement hashes, admission-profile provenance build gate | Protect no safety property; blocked builds and tests | `648f44a`, kernel `94afd875d`; lease replaces measurement (lane E1) |
| Hand- or agent-written "clean" components (pipe, tmpfs file, tty, eventfd) and a redone live-replacement demo | Direction requires fully automatic compilation of existing kernel code; live replacement was already shown on 2026-08-15 (`55197fe`) | removed in `74388c3` |
| Proposal to translate components with an AI agent plus differential tests | Rejected by the operator the same day: no AI rewriting, all components compiled | `a1afd7c` → `10322c0` |
| Regex extraction + hand shim to get pipe code into arena BPF (E1 harness) | Feasibility measurement only; the product path is in-Kbuild LLVM passes on an `ebpf` arch port | `experiments/e1-carrier/README.md` |
| BPF codegen directly from x86 Kbuild IR | x86 inline assembly and flags; LLVM BPF backend crash | `02a00b9`; replaced by the arch port (`a3355f0`) |
| Lane rules: stop after three blockers, exclusive path ownership, `-j4`/guest-size limits, "no kernel changes" | Caused lanes to stop or wait instead of fixing the dependency | `648f44a` and lane preamble |
| eBPFOS-added L1 restrictions without a safety property (test-run ban, BTF-ID ban, meta publisher programs, authority ceilings, state-map shape rules) | Stock verifier plus root privilege already provide the safety | `runtime/RESTRICTIONS.md`; removal in progress (lane R) |
| Research-skill links, old devcontainer and autonomous assistant goal service, TLA+ model of the old admission design, old narrative docs | Influenced agents toward the old workflow; described removed designs | `d46a0ee` |

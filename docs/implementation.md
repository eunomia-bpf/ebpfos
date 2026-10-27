# Implementation TODO

The current work follows [the design's staged plan](design/README.md). Rules live in [AGENTS.md](../AGENTS.md); acceptance evidence lives in [acceptance-pocs.md](acceptance-pocs.md). Earlier phases and lane reports are preserved in [history](history/2026-10-25-implementation-before-organization.md).

## Goal

The minimal kernel that runs BusyBox, compiled automatically from unmodified
Linux source into verified eBPF components, boots and runs BusyBox with no
native kernel code except KOperations; then larger configurations.

## Headline

Two levels, both from the whole-image batch (lane WK,
`experiments/wk-whole-kernel/STATUS.md`): functions admitted on their own
out of the image's IR functions (the gradient), and closure-complete
functions (every member of the call closure admitted, no external native
dependency); then whether the kernel boots and runs BusyBox as eBPF.

## Priorities (ordered, 2026-10-27)

0. **Organization.** Design documents are supplemented and split (`docs/design/`). The code layout follows the code map: guest files go into one package and stale directories are removed. The operator's words are recorded verbatim. This list is current.
   - **One command per product, not scripts.** tools/ and runtime/ have 244 standalone script entry points outside the tests: 91 in the census alone, 20 in the compiler planner, 10 in the component linker. Each product exposes one command with subcommands and keeps the rest as library code:
     - the compiler driver (P);
     - the census and evaluation command (WK);
     - the linker library and command on libbpf (RT);
     - the guest package (WK).
     Experiment directories keep only config, CSV and analysis.
1. **Unblock callers.**
   - A function with an unlowerable construct stays native as a whole, and its callers compile against it (P).
   - Unclosed indirect calls follow option C (P).
2. **Low-level dyn-link PoC, now** (U): syscall entry, page fault, `__switch_to` and virtio-blk, relinked live with native versions in the eBPF link form. Assembly stays native, and no KOperation work is done.
3. **Dyn link in eBPF form** ([design/linking.md](design/linking.md)):
   - an entry-replacement bpf_link, the native program type, cgroup selection, generated operations-table objects and bpftool (V);
   - component discovery, and the library and command (RT, [design/components.md](design/components.md)).
4. **LLVM and verifier.**
   - Frames over 512 bytes and the x86 calling convention, through the LLVM BPF backend, the JIT and the verifier (P).
   - Raised verifier budgets and field-range facts for loop bounds (U after the PoC; [design/verifier-scope.md](design/verifier-scope.md)).
5. **Census after each step**, reported by tier (WK).
6. **Then:**
   - land options A–D (P);
   - E, F and the differential check (U);
   - the migration epoch for owned types (V);
   - the `%gs` per-CPU class (U);
   - component evaluation against livepatch and sched_ext (WK).

## Lanes

| Lane | Current work (priority order, 2026-10-27) |
|---|---|
| P | 1, then 0 (one compiler driver for the planner and linker scripts), then 4 (LLVM BPF backend, JIT and verifier support for frames over 512 bytes and for the x86 calling convention), then 6 (options A–D). |
| U | 2 (low-level PoC), then 4 (verifier budgets and field-range facts), then 6 (E, F, differential check, per-CPU). |
| RT | 3: component discovery, component versions as BPF objects, and the libbpf-based library and command. |
| V | 3: entry-replacement bpf_link over journals, native program type, cgroup selection, generated operations-table objects and bpftool; then 6 (migration epoch). |
| WK | 0 (guest files into one package; one census and evaluation command replacing the 91 census scripts), 5 (census by tier after each step), then 6 (component evaluation). |

# Z status (2026-10-01)

- First target: unmodified pinned `fs/eventfd.c`; pipe follows.
- Works: BPF arch front end plus LLVM plugin emits verified eventfd IR and a diagnostic eBPF ELF for the read/write/poll/release closure, with no source regex or per-function shim.
- Raw: `results/z-eventfd-20261001/` and `results/z-eventfd-arch-final-20261001/`; 50 reused generic and 18 local arch headers across eventfd and generated-header builds. BPF bounds, scheduler offset, and time constants are generated from pinned sources with no x86 generated headers.
- E2 boundary: `eventfd_ctx`, 25 exact crossings, two families. IR inventory: 49 owned GEPs, 18 foreign candidates, 13 sync candidates, seven allocation candidates.
- Normal x86 Kbuild: `results/z-eventfd-kbuild-20261001/` built unmodified `fs/eventfd.o` with the pass (five retained definitions). Owned struct is 40 B there versus 48 B on BPF arch.
- User-copy step: kernel `e0a0c8728` adds scoped bounded copy/access kfuncs; BPF arch now maps Linux inline user copy to them. `results/z-usercopy-kbuild-20261001/build.log` builds L1 services; `results/z-eventfd-usercopy-20261001/eventfd.o` has no `_copy_from_user` undefined symbol.
- Route generator validates `read_iter`, `write_iter`, `write`, `poll`, and `release` against pinned `file_operations` BTF and emits signature groups in kernel `446ee6034`.
- Kernel `39affdc71` adds opt-in generic `.write`, poll, and release dispatch; `results/z-route-kvm-20261001/guest2/guest.log` passes live eventfd write/poll/read Linux fallback and routed close in four-vCPU KVM. Component takeover is untested. Component release needs native-state retirement at migration.
- KVM: prior `results/z-eventfd-arch-kvm-20261001/guest.log`, real Linux 7.1.8, four vCPUs; libbpf stopped on `_copy_from_user` before verifier. New object has not been guest-loaded yet.
- L1 gaps: IRQ spin locking, typed wait/wake/iter-copy imports, and migration still need lowering. E2 task bitfield label aliases `in_eventfd` to its storage word.
- IR root report: `results/z-eventfd-roots-20261001/`; all 11 BPF entry GEPs (nine under x86 Kbuild) for owned state start at native `file.private_data`. No arena offset/handle origin exists yet.
- Arena pass: `results/z-arena-roots-20261001/` builds linked BPF ELF: five E2-selected scalar-field accesses moved to AS1; a component hash map holds handle→arena offset, and missing roots return an error. No native-pointer cast. Other native uses need imports.
- Root-map probe: `results/z-arena-root-kvm-20261001/guest8/guest.log` loads and executes create/lookup, AS1 field write/read, and remove on stock Linux 7.1.8 in four-vCPU KVM (`TEST_RESULT 0 RETVAL 0`). First-page offset zero collision was fixed with a component guard page.
- Import pass: `results/z-file-flags-20261001/` lowers bounded `_copy_to_iter` and both E2 `file.f_flags` loads to scoped kfuncs; IR verifies and BPF codegen succeeds. Kernel `0f137cdfc` adds the file-flags service. Remaining imports include IRQ lock, wait/wake, task fields, and lifetime.
- Root guard now runs at each retained function entry, before any source lock; `results/z-eventfd-root-entry-20261001/` verifies IR and emits BPF ELF.
- Next: those imports, migration, loop/entry lowering, then stock-verifier load. Arena compat gives isolation, not verification.

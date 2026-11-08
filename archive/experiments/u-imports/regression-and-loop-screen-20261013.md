# Scoped regression readback and loop-bound screen

The CPU bit-clear body admits in the selected four-GiB KVM check. This does
not establish recovery in WK: its compiler and kernel context differ from
the completed `wk-20261012T212637Z` run. No product rule or original-body
admission gain is claimed in this diagnostic step.

Raw evidence is retained, compressed, in
`results/u-clear-cpu-regression-20261013/` and
`results/u-max-loop-counts-20261013/`. The adjacent CSV contains sixteen
observations. Both checks read canonical LLVM 18 source from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc` without copying it.
No whole-image compilation or load batch was run.

## Admission-loss readback

Eight of the twenty-eight lost named admissions were recovered from WK's
existing cache receipts. The interrupted receipt search did not recover the
other twenty; missing logs are not treated as verifier rejections.
`context_equiv`, `shmem_match`, `super_s_dev_test` and `get_eff_addr_reg`
stop at the diagnostic caller's exact BTF pointee/offset obligation.
`load_ucode_intel_ap` stops at the call to `__apply_microcode`: the argument
does not satisfy its non-null contract. `prb_read_valid_info` stops at the
native ring reader's trusted-reference obligation. These are real checks,
not permission to weaken the pointer contracts. `get_xsave_addr` and
`__raw_xsave_addr` load successfully, but their retained level-one logs
omit the root's named-body verdict. A successful load alone does not supply
WK's missing named evidence. The raw receipts, JSON, verifier and libbpf
output are retained separately for all eight.

The original `bpf_cpumask_clear_cpu` was extracted by name (canonical source
ID 9953; prepared WK ID 9938). Its scalar CPU index has a source comparison
against `nr_cpu_ids`; its original locked bit clear uses the existing generic
atomic lowering. The diagnostic entry allocates a 512-MiB argument span,
because that span follows the full unsigned bit-index domain. In a one-GiB
guest the load process prints `Killed`, without a verifier verdict or an
OOM diagnosis. The exact object in a four-GiB guest admits its named body:
23 slots, 37 processed instructions, two states, unchanged one-million
instruction limit. This is load-only evidence, with no entry execution or
native differential comparison. The raw guest command records the actual
memory setting. Both use L1 image
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`,
not WK's `fb4facfe88af` image. The source, lowering logs, object preparation,
both guest serial logs and final verifier output are retained.

## Loop-bound screen

Six selected original functions were queried with LLVM ScalarEvolution after
`loop-simplify`. `groups_search`, `dec_vli`, `perf_event_validate_size` and
`crc32_validate` have no constant maximum backedge count. The decoder's
source counter persists in a field and its arguments can alias; assuming
that it starts at zero would change the permitted source inputs.
`hid_check_keys_pressed` has eleven maximum backedges for an inner bitmap
loop, and `compare_pnp_id` has three for its inner digit comparison. Their
outer list walks remain unbounded. A maximum-count rule therefore would not
admit either original function by itself; the latter also retains callee
closure obligations. No such compiler change was made. The six compressed
query logs retain the complete reported loop expressions; no BPF objects,
KVM guests or execution claims accompany this screen.

The BusyBox priorities remain `_find_next_bit` and
`pcpu_next_md_free_region`. Earlier finite steps still require the real
pointer transport and runtime completion contract before they replace those
original functions. No annotations, KOperations or kernel changes were
added here. Manual annotations remain one in total.

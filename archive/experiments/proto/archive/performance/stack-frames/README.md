# Lowered BPF stack frames

Question: how many kernel functions exceed the 512-byte BPF stack after
lowering, and by how much?

Setup: read WK's completed `wk-20261009T212020Z` table (20,965 functions), then
extract only its **17 stack-limit diagnostic candidates** with the matching
newer prepared inventory. Use the saved LLVM 18.1.3 passes, then ask LLVM to
emit `.stack_sizes` metadata. For this host diagnostic only,
`llc -bpf-stack-size=65536` permits emitting the original oversized accesses so
their frame sizes can be read. It does not change verifier limits, rewrite
bytecode, or make any candidate safe. No whole-image compilation was run.

**Fourteen measured frames exceed 512 bytes; three are exactly 512.** The count
is a lower bound for the image: 13,893 functions emitted ordinary objects in
WK, and failures before stack layout can hide further large frames. This is
not a complete stack inventory for functions that failed earlier.

| Function | Frame bytes | Excess above 512 |
|---|---:|---:|
| `initcall_blacklisted` | 768 | 256 |
| `kallsyms_lookup_names` | 624 | 112 |
| `kallsyms_lookup_size_offset` | 512 | 0 |
| `ftrace_match_record` | 704 | 192 |
| `trace_seq_print_sym` | 768 | 256 |
| `event_trace_init_fields` | 520 | 8 |
| `bpf_is_state_visited` | 728 | 216 |
| `btf_func_null_args` | 1,144 | 632 |
| `perf_event_ksymbol` | 592 | 80 |
| `proc_pid_wchan` | 528 | 16 |
| `HUF_decompress4X2_usingDTable_internal_fast` | 560 | 48 |
| `vt_disallocate_all` | 512 | 0 |
| `con_unify_unimap` | 656 | 144 |
| `con_set_trans_new` | 512 | 0 |
| `serial_pnp_probe` | 832 | 320 |
| `get_next_block` | 528 | 16 |
| `symbol_string` | 704 | 192 |

These are the root's allocated BPF frames after lowering/register allocation,
including spills. Emitted auxiliary read helpers have zero-sized frames in
these units. They do not include the accumulated stack of a real call chain.
Ordinary LLVM codegen reproduces its stack-limit diagnostic for all seventeen.

Three tiny load-only controls were emitted with the same diagnostic option
and offered to the unchanged canonical stock `2d3e88d9f` verifier in KVM:
512 bytes loads; 520 rejects `invalid write to stack R10 off=-520 size=1`;
1,024 rejects the same at −1,024. None was executed. Ordinary LLVM also
rejects the 512-byte control. What it teaches: LLVM's diagnostic is not itself
a count of frames strictly above the kernel limit. A boundary diagnostic and
a genuinely oversized frame need separate reporting; allocating elsewhere is
not justified merely by the backend's generic advice. The verifier still
rejects visible oversized accesses, regardless of LLVM's emission setting.

Raw: `results/proto-stack-frames-20261010/`: compressed WK candidate table,
compiler logs, diagnostic objects, decoded stack-size metadata, rows,
`default-limit512.log.gz`, and `kvm/limits.tar.gz` plus serial and stock verdicts.

```sh
python3 archive/experiments/proto/archive/performance/stack-frames/run.py \
  --compiler .build/wk-whole-kernel/20261010T001808Z \
  --inventory results/wk-20261010T001808Z/functions.tsv.gz \
  --out results/proto-stack-frames-repeat
```

Requires the core prototype's built `boundaries` diagnostic.

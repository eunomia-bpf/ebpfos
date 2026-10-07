# RCU closure dependency diagnostics

The linker-storage retry's first missing definition, `init_top_pgt`, was not
the only outstanding dependency. The selector can now report every known
dependency failure without stopping its scan at the first declaration.
**No Linux RCU read-side closure is admitted or executed by this result.**
The adjusted-view fix remains complete; the user-memory pilot remains after
the unfinished read-side pilot. Confirmed Linux coverage is unchanged.

## Compiler change

`closure_tool.cpp --diagnostics REPORT.json` inventories known source
references and named machine transfers after a missing definition or
unresolved call. The graph includes references through storage initializers,
so a callback or boot-data dependency is visible as well as ordinary calls.
The scan follows only existing source operands and decoded named transfers;
it creates no body, initializer, execution context or replacement call.

The default keeps its existing first-failure behavior. Diagnostic mode returns
failure if it finds any unresolved dependency and writes neither bitcode nor
a source selection. A successful diagnostic uses the existing extraction
path. Partial assembly decoding and file assembly remain explicit limits:
the report does not establish machine-code completeness. It is a compiler
failure report, not an admission result or a minimum-closure computation.

## Original-source results

All cases use the same original-source module from the
[linker-storage retry](TYPE-CLOSURE-RCU-STORAGE.md). It retains the decoded
scheduler thunk and original storage reservation; no call path is specialized
away. Storage initializer references make these inventories conservative.
Unresolved indirect targets can add further dependencies.

| Selected exports and owner | Defined functions | Function declarations | Referenced storage | Missing storage | Result |
|---|---:|---:|---:|---:|---|
| `bpf_rcu_read_lock`, `get_task_cred`, `bpf_rcu_read_unlock` | 5,067 | 221 | 6,121 | 50 | Rejected dependency scan |
| `__srcu_read_lock`, `__srcu_read_unlock` alone | 2 | 0 | 0 | 0 | Source-name selection only |
| SRCU pair and original `console_srcu` initializer | 5,067 | 221 | 6,121 | 50 | Rejected dependency scan |
| `init_srcu_struct` and SRCU pair | 5,068 | 221 | 6,121 | 50 | Rejected dependency scan |

Each rejected scan reports **1,418 failures**: fifty external storage
definitions, 221 external function definitions, 1,052 indirect-call sites and
95 named machine-call sites whose bodies are unavailable in this module.
The latter name five distinct targets: `__clear_pages_unrolled`,
`__sw_hweight64`, `preempt_schedule_notrace_thunk`, `rep_movs_alternative`
and `write_ibpb`. These are observed failures, not an exhaustive inventory
of unsupported instructions or all future callees.

The original enter/read/exit graph includes these paths:

```text
get_task_cred -> preempt_schedule_thunk -> preempt_schedule
  -> preempt_schedule_common -> __schedule -> init_mm -> init_top_pgt
get_task_cred -> preempt_schedule_thunk -> preempt_schedule
  -> preempt_schedule_common -> current_task -> init_task -> init_stack
```

`init_top_pgt` has a zero initializer in the source assembly, with original
page alignment. Reading its native bytes into a private map would not supply
its alignment, page-table role or execution context. `init_stack` also remains
unresolved. Neither object is fabricated or imported by this diagnostic.

The two-body SRCU selection has no source globals because its domain is an
argument. This does not supply that domain, its current-CPU counter instance
or its constructor. Its original counter updates and full barriers remain
instructions to compile. Adding a real source owner retains its work/timer
bindings and their dependencies; no callback is nulled to reduce the graph.
The pair-only selection therefore supplies no closure-pilot credit.

## Verification and reproduction

The regression reproduces the old scan stopping before a downstream machine
callee and storage initializer. Diagnostic mode retains those dependencies
and reports missing storage, C and assembly bodies, indirect transfers and
an unresolved alias together. All failed scans emit no closure or selection.
The six existing assembly-call failure controls still reject in both modes.
Successful extraction is byte-identical to the previous compiler in default
and diagnostic modes; successful source-name selection is unchanged.
These are host compiler diagnostics: **zero new stock admissions and zero
KVM cases**. The separately reported storage fixture's 2,048 KVM pairs are
not rerun or counted again here.

```sh
clang++-18 -O2 $(llvm-config-18 --cxxflags) -std=c++17 \
  -I kernel/tools/lib -I kernel/tools/include \
  experiments/v-verifier/closure_tool.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core irreader bitwriter \
    transformutils mc mcparser x86) \
  /workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a \
  -lelf -lz -lzstd -o .build/v-closure-diagnostics/closure-tool
python3 experiments/v-verifier/test_closure_diagnostics.py \
  --tool .build/v-closure-diagnostics/closure-tool \
  --previous-tool .build/v-assembly-closure/closure-tool \
  --out results/v-closure-diagnostics-20261007/final/unit
.build/v-closure-diagnostics/closure-tool \
  --input results/v-rcu-linker-storage-verified-20261007/owned-source.bc \
  --root bpf_rcu_read_lock --root get_task_cred --root bpf_rcu_read_unlock \
  --diagnostics results/v-closure-diagnostics-20261007/final/rcu.json \
  --graph results/v-closure-diagnostics-20261007/final/rcu.tsv \
  --selection results/v-closure-diagnostics-20261007/final/unused-selection.json \
  --out results/v-closure-diagnostics-20261007/final/unused.bc
```

The final command returns 1 and writes only diagnostics and the graph.
LLVM 18.1.3; original Linux source
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`. Source IR SHA256
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
storage-retaining diagnostic input SHA256
`ada5b1901ab7b96357716b211ad75d48acd5759812dd0b28885620c91c11b2f5`;
compiler SHA256
`06285abf935825047f4c0589a624a6d1c1adecbcae3e719428d8af4abc743a19`.
Raw commands, logs, graphs, unit outputs and final compiler/source snapshots
are under `results/v-closure-diagnostics-20261007/`.
The archive `results/v-closure-diagnostics-20261007.tar.gz` contains 133
files, SHA256
`afe629520e24e7aa0f6c86b5c195f700c65cec7d35b0e54b5f0133e9a7893157`.
Every payload was read back and compared with its expanded raw file; the
record is `results/v-closure-diagnostics-archive-readback-20261007.json`.

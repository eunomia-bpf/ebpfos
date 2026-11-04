# Source memory writes and per-CPU field authority

The complete published BusyBox **field-authority group contains seven
functions**. One gains an independently admitted body and a complete KVM
load: `kernel_fpu_end`. Three first stops clear; `invoke_rcu_core` and
`perf_event_task_tick` then reject their native calls for missing pointer
lifetime. The other four retain their original stops. [Paired verdicts and
2,048 differential records](data.csv). WK's next containing measurement is
pending; this is no new BusyBox closure total.

Regressions were checked first. WK's
[467-root partial batch](../../../archive/history/wk-runs/wk-busybox-prepared-20261014T090400Z/analysis.md)
assigns its three losses to V scalar pointer provenance. U's largest
completed open-boundary group remains 29 reference/trust failures. Its
preceding complete source screen identifies caller typing, four stored
pointer/CPU origins and two callback containers; the NULL-contract step
supplies no missing lifetime. This step repairs the independent seven-function
write group instead of treating a stronger precondition as a valid caller.

## Compiler rule

The source write table runs before assembly lowering. It omitted decoded
memory-destination MOVs even though the lowered functions already carried
their exact destination footprints. The field analysis now queries the same
LLVM MC decoder that existing instruction lowering uses. It records the
actual operand and 1/2/4/8-byte span without changing the instruction, CPU
selection or source IR. Both ordinary and GS writes use the normal source
layout and scalar/pointer leaf checks. Unions, bitfields, crossed members,
unknown addresses and ambiguous instructions keep their existing refusals.
Pointer-store values remain independent checked obligations.

Two additional source-binding omissions were required to recover the measured
writes. C typedefs retained in native BTF but omitted in Clang debug types
now compare through their underlying types. Record layouts, qualifiers and
pointer tags still require their existing checks. Verified source per-CPU
members now use the whole original area's type and member offset in the
write table, matching the pointer that lowering gives the verifier.
Initialized source templates and retained externs share that coordinate
system. These changes supply destination identity, with no new pointer
trust, lifetime or non-null field fact.

The three added rows are compiler-derived: `kernel_fpu_allowed` at 90176/1,
`rcu_data.rcu_cpu_has_work` at 155212/1 and `perf_throttled_count` at 142320/4,
all under actual `__percpu_layout` type 25216. L1 checks the current function
and each actual write. No new descriptor, native entry, kernel change or
verifier budget is introduced.

## Evidence

Raw is compressed under **`results/u-open-obligations-20261014/`**. The seven
ELFs are restored byte-for-byte from WK's retained objects, rather than
recompiled for the comparison. Both arms use the same loader, stronger L1
image, four CPUs, 4096 MiB and unchanged limits. Before uses WK's original
named authority rows. After adds only rows derived from the seven recovered
source units. The final 14 terminal receipts are in `scope-*`; the one
admission processes 16 instructions. `authority-pairs.json.gz` retains all
object hashes and exact new rows. Source restoration, preparation, load and
readback are reproducible with the adjacent scripts. No whole-image analysis
or batch ran in U.

**21 new host controls**, 36 existing field controls, 20 BTF object controls
and 23 trusted-forwarder controls pass. The old field tool fails the new
source-store control. The new controls cover all four immediate/register
widths, typedef aliases, ordinary stores, pointer NULL/integer writers,
refused addresses, overlays and a changed physical layout. They check that
source IR and repeated tables stay identical. Source snapshots, exact build
commands, tool binaries and host artifacts are retained compressed.

**2,048/2,048** private scalar-store records match separate native Linux,
including every output byte, the untouched neighbor and the result. This
instruction-family control uses the same memory MOV decoder and existing
lowering, with a stock 16-byte scalar-record argument. Both guests use four
CPUs and 1024 MiB. The original FPU/RCU/tick bodies are load-only; this control
executes ordinary private memory rather than those kernel effects.

Compiler snapshot base is `7c40f0cf1` plus the three product changes, LLVM
18.1.3. Original WK compiler/image are `bd50987d7b`/`2922b6f3174a`; no old
admission receipt is reused against the stronger image. Actual paired L1
image SHA256 is `9a5bdef670915a238e4284f33e0b717718e256fce323dc42bc88257813f61d5f`,
vmlinux `0223b59795eddb429b6861758da16b0b3412816cf0ddd1bc36346bfe126c5576`.
Separate native image is
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
`identity.json.gz` records the actual loader/tools and guest settings.
Canonical IR, BTF and images are reused in place.

## Remaining stops and attempts

`invoke_rcu_core` now reaches `try_to_wake_up` with a task reloaded from CPU
storage; `perf_event_task_tick` reaches `perf_adjust_freq_unthr_context` with
an interior CPU-area pointer. Both need an actual pointer lifetime.
`rcu_qs` remains at a union; `signal_setup_done` at a bitfield;
`get_free_pages_noprof` at an allocation result; `__x64_sys_arch_prctl` still
lacks authority for its first task write. Those are not granted by this rule.

The allocator closures are unchanged. Latest WK partial feedback names a
scalar access at instruction 76 in `pcpu_next_md_free_region`, attributed to
V on different artifacts. U's last matching scan checks reject nullable
metadata arithmetic (63/60 processed), and the real scan inside
`pcpu_chunk_refresh_hint` rejects nullable metadata at 877432 processed.
Neither is newly admitted here.

`initial-source-query/` retains 14 rejected loads before the source bindings
were repaired. The intermediate binding repair and final decoder extension
produce the same seven authority sets; only final receipts count. Initial
fixture attempts include a license-symbol collision, a C++ observer build
error and an incorrect `arg:sz:16` tag, which denotes a size argument index,
not a fixed extent. The tag's loads rejected before execution. The final
fixture removes that tag and uses the scalar record's stock size. Earlier
attempts and native outputs remain under the named `initial-*` directories;
only the final complete-record comparison receives execution credit.

**Production annotations added 0; existing total 1.** One test-only size tag
was added and removed; final test annotations added 0.

# An agent changing its own kernel

The case study is one real kernel bug fix, published into a running kernel by an
agent and observed from userspace, on the image the tree already has.

## The change

`ring_buffer_iter_dropped` in `kernel/trace/ring_buffer.c`, from the upstream fix
"ring-buffer: Fix reporting of missed events in iterator" (kernel commit
`fbbc72db89a5da91ab7872082e05f96be0ecc5d4`, upstream `a254b6d13b0e`).

The defect is a read-then-clear:

    buggy:  bool ret = iter->missed_events != 0; iter->missed_events = 0; return ret;
    fixed:  return iter->missed_events != 0;   (cleared in rb_iter_reset instead)

The fix touches three functions, and the package carries all three:
`rb_iter_reset`, `ring_buffer_iter_advance`, `ring_buffer_iter_dropped`.

## Why this pair

Of the 105 pairs in `../uc2-agent-self-change/real-bugs/pairs.csv` (97
functions), only one is runnable end to end: 84 are refused by both verifiers, 16
by both bindings, and every file-metadata or path target fails for one uniform
reason, `native_extern_requires_trusted_tier`. This is pair 87,
`ring_buffer_iter_dropped`, both versions verified.

## The observable

`read(2)` on a trace file in tracefs walks

    s_next -> trace_find_next_entry_inc (trace.c:2677)
           -> __find_next_entry -> peek_next_entry (trace.c:2360)
           -> ring_buffer_iter_dropped -> *lost_events = -1
           -> print_trace_line prints "CPU:%d [LOST EVENTS]" (trace.c:3199-3204)

Not gated by any trace option. `iter->lost_events` is an output parameter of
`__find_next_entry`, overwritten on each call.

The writer puts an iterator into the reset path -- the only place that sets
`iter->missed_events = 1` -- when it passes the iterator's head
(`ring_buffer.c:3328`). So the defect needs a reader that falls behind a writer.

## The probe

`tworead.c`: one `open()`, then per repetition two reads through that same file
description, counting `[LOST EVENTS]` in each. The claim is about the **second**
read: under the buggy body the first read consumes the indication and the second
finds none; under the fixed body it survives.

Independent opens do not show this, because each open starts a fresh iterator.
Jobs 931-933 measured exactly that: 10-30 separate `cat` reads per side gave 0-2
hits, in no stable direction.

Buffer size matters and is not monotonic, measured: 128 KB gave 1-vs-2 of 10
reads, 32 KB gave 2-vs-1 of 30, 8 KB gave 0-vs-0 of 30 (a few-hundred-entry
buffer drained before the writer refilled it; entries-in-buffer fell to 722).
The harness runs 32 KB.

## What the runs found: publication succeeds, execution does not

Every run from 929 on publishes the same way:

    linked_entries 3, restored_entries 3, returncode 0, publication_attempted true
    functions: rb_iter_reset, ring_buffer_iter_advance, ring_buffer_iter_dropped
    each: publication {mechanism "kernel_rule", published true, restored true}
          tier "verified", execution_tier "trusted"
    verifier log: "trusted kernel tier: no resident native target; no entry binding"

Job 935 read the trace through two independent file descriptions, one in each
cgroup, and every repetition matched the other side exactly -- same index, same
counts (`switched 0 0 2`, `sibling 0 0 2`, ...). The two sides cannot be
distinguished because **neither runs the replacement body**. The chain:

1. Every entry loads with `BPF_F_TRUSTED_KERNEL` on the image path, unless the
   run is verify-only. **Every run tabulated below used the loader before
   2026-11-15, which forced that flag on the publication path too**, so the
   chain below is the one those runs measured. Since then the publication path
   keys the flag on the entry's tier (see "Which version reaches the kernel"), so
   a verified version loads WITHOUT it and keeps its `attach_btf_id`; that is
   what makes the entry binding reachable, and the runs below predate it.
2. The kernel therefore reports the entry's tier as trusted (`syscall.c:5300`).
3. For trusted + `BPF_PROG_TYPE_TRACING` + `BPF_TRACE_REPLACE`, the loader
   forces `attach_btf_id = 0` and `attach_btf_obj_fd = 0`
   (`runtime/link/image_link.c:157-164`, "Trusted function entries need no
   tracing trampoline").
4. With `btf_id == 0` and no target program the verifier logs "no entry
   binding" and returns success (`kernel/bpf/verifier.c`, the
   `prog->aux->trusted_kernel && !btf_id && !tgt_prog` arm).
5. No target means no `task_view_prepare` text patch: `view->text_count` stays
   0, `ftrace_text_reserve` is never called, and nothing is written into any
   entry.

`CONFIG_FUNCTION_TRACER` is off and the image has no `__mcount_loc`; `nm` finds
no `ftrace_text_reserve`, so `include/linux/ftrace.h`'s `#else` inline compiled.
That closes the ftrace *reservation* route only. It does NOT by itself prove
there is no patch: `ebpfos_view_entry` (function_native.h:21) falls back to
`address + (is_endbr ? ENDBR_INSN_SIZE : 0)`, so a private page view still gets
an instruction address.

The load-time message is also narrower than it looks. `target_btf_id` in the
receipt is populated -- 81216, 82853, 82854 for the three functions -- so the
LINK carries real targets even though each entry LOADED with
`attach_btf_id = 0`. `task_view_prepare` therefore has targets, and
`rule_prepare_view` builds a ptview whenever `changes.count` is non-zero
(kernel_rule.c:206-215). What the load-time line establishes is that the load
needed no trampoline, not that no entry is patched at publish time.

So the honest statement before the drain measurement was: the two sides showed
no difference, and there were two candidate causes -- no patch at all, or a
patch bound to a scope the reader was not in. Draining the buffer separates
them.

So on this image the `kernel_rule` mechanism loads and restores correctly and
still cannot change what a caller of a plain function executes. Per-object
selection of a struct_ops table is a different path
(`ebpfos_operations_for_object`), and it is compiled only when
`CONFIG_EBPFOS_AUTOBIND` is **off**: `net/socket.c` guards
`socket_bind_operations` with
`#if defined(CONFIG_EBPFOS) && defined(CONFIG_X86_64) && !defined(CONFIG_EBPFOS_AUTOBIND)`
(lines 319, 329, 380, 399), so AUTOBIND's automatic cgroup selection takes the
place of a per-object bind. The next step therefore switches the option
*off*, and `configs/aot-per-object.config` is that one-symbol fragment.

## Results

Scope, publication and the live window are proven; the bodies are
indistinguishable. `results.csv` holds every run.

The null body result has a configuration cause, not a patch defect. These runs
used the `04-isolation` image (built 02:49), whose fragment sets
`CONFIG_EBPFOS_AUTOBIND=y` (configs/aot-isolation.config:15). Under AUTOBIND the
per-object bind is not compiled: `net/socket.c` guards it with
`!defined(CONFIG_EBPFOS_AUTOBIND)` and otherwise reduces
`socket_bind_operations()` to `return 0;` (line 357). So on that image a
`struct_ops`-style table entry could not have been selected per object at all,
which is consistent with every reader seeing the same body. The per-object image
-- `04-isolation` plus `configs/aot-per-object.config`, `AUTOBIND=n` -- is the
first on which that route exists. Job 985 built it and it boots: the receipt
reports `passed: true`, `failure_marks: []`, and product sizes that match the
installed `inputs/aot.bzImage` (6,554,624) and `inputs/aot.vmlinux`
(177,225,088) byte for byte. Its own run log
(`raw/steps-per-object-20261115/config.log`) records the one-symbol fragment:
line 3 passes `--extra-fragment configs/aot-per-object.config` and line 226
reports `Merging configs/aot-per-object.config`. `nm inputs/aot.vmlinux`
shows `socket_bind_operations`, `ebpfos_operations_for_object` and
`ebpfos_ptview_bind` once each, so the per-object route is linked into that
image; on the AUTOBIND image the first of those three reduces to `return 0`,
which is the difference the earlier runs could not show.

The tree later reconfigured itself for the 02-network rung, so `kernel.config`
now describes that configuration, and the next build replaces
`inputs/aot.bzImage` in place (one image, one base). The statements above are
read from the receipt, which keeps its bytes; the sizes and the symbol counts
belong to the image 985 installed.

Run 25 is the one that matters, because it is the first where all three
preconditions hold at once:

| condition | evidence |
| --- | --- |
| scopes differ | `0::/switched`, `0::/sibling` from each reader's own `/proc/self/cgroup` |
| the link is live during the reads | serial console order: `publish-started`, `trace-...`, `publish-done` |
| the change is really different | the published object carries the clearing store (`*(u32 *)(r1 + 0x58) = 0`), while the tree's body is a plain read |
| publication succeeded | `linked 3`, `restored 3`, `publication_attempted true`, `rc 0`, `publication {mechanism kernel_rule, published, restored}` |

Result: **80 reports on each side, and identical per-step sequences.**

    0 0 2 4 2 3 3 3 3 2 3 3 3 2 3 2 3 4 3 3 3 3 3 2 3 3 3 3 3 3   switched
    0 0 2 4 2 3 3 3 3 2 3 3 3 2 3 2 3 4 3 3 3 3 3 2 3 3 3 3 3 3   sibling

### The ordering bug that made every earlier run say the same thing

Until run 25 the harness started the readers **after** `/image-link` exited, and
image-link detaches its link on exit (`runtime/link/image_link.c:899-903`:
`bpf_link_detach`, then prints `restored`). So the patch was gone before the first
read, and the two sides could only agree. I had read `restored 3` as success; it
is the mark of the window closing. Every earlier "no difference" row in
`results.csv` was measured that way and is superseded by run 25, which keeps
image-link in the background while the readers run inside its `sleep`.

### What the code says about that

Two facts limit where a difference can appear at all, both read from the tree:

- `trace_find_next_entry_inc` (trace.c:2678) advances only when an entry is
  found, and `ring_buffer_iter_advance` clears `missed_events` unconditionally
  (ring_buffer.c:6274). So every step that returns an event clears the flag
  under **both** bodies. Runs 20 and 21 demonstrate this: 948-style reporting
  on both sides, then `setup 1 / second 0` on both.
- The bodies can therefore differ only at a peek that reports a drop and yields
  no entry -- a losing CPU in the merged walk. `__find_next_entry`
  (trace.c:2402-2415) keeps only the winner's `lost_events`, but `dropped()` is
  asked for every CPU, so a loser's answer is produced and then discarded. Run
  24 targeted exactly that with three pinned writers and still measured equal
  totals.

### Read shapes tried, and why each failed

| shape | buffer | outcome |
| --- | --- | --- |
| drain to EOF | 32 KB | reader keeps up with the writer, never lapped (13) |
| 512 B step, 50 ms pause | 8 KB | pause below the ~105 ms turnover (18) |
| 512 B step, 200 ms pause | 8 KB | laps occur, but reset steps report 0 on both sides (19) |
| per-CPU `cpu0`, pinned writer | 8 KB | instrument works, both sides equal (20, 21) |
| merged, 3 pinned writers | 8 KB | reports seen, totals equal (24) |

The arithmetic that decided each: the writer emits ~6,600 entries/s; a 690-entry
buffer turns over in ~105 ms, so any shorter pause cannot lap the reader. A read
also consumes what it returns, so a large step empties the buffer the writer
needs to fill.

## Why `struct_ops` does not cover this

`struct_ops` binds a value to a **type**, at registration time, for every object
of that type: `static struct bpf_struct_ops` is declared per type (e.g.
`net/ipv4/bpf_tcp_ca.c:15`), `bpf_struct_ops_desc_init` builds the descriptor
(`kernel/bpf/bpf_struct_ops.c:331`) and `btf.c:10925` calls it once for the
type. A `struct_ops` map then owns one table for that type.

Three consequences for this experiment:

1. **Scope.** A `struct_ops` registration has no notion of a task or a cgroup.
   "One agent runs the fixed body and another runs the old one" cannot be
   expressed: both would share the registered table.
2. **Type coverage.** `ring_buffer_iter_dropped` is a plain function, not a
   callback field of any registered type, so no `struct_ops` type contains it.
   Replacing its body is exactly what a table cannot do.
3. **Unregistered types.** `struct_ops` needs a descriptor per type at build
   time. A new type therefore means a kernel build, which is the thing an agent
   changing its own kernel is supposed to avoid.

The mechanism this experiment uses instead is a link whose scope is a cgroup:
`bpf_kernel_rule_link_create` takes `target_fd` = a cgroup
(`kernel/ebpfos/kernel_rule.c:497-505`) and stores it in `generation->scope`,
so the change applies to the tasks in that scope and is restored when the link
goes away. That is a scope `struct_ops` has no place for.

What the runs measured is that this link publishes and restores correctly, into a
scope no `struct_ops` registration can name, and that with the link live the
changed body of `ring_buffer_iter_dropped` does not change what the scope's reader
observes on this image (run 25, 80 reports each side, identical sequences).

Note what the trusted-tier `attach_btf_id = 0` at load does NOT prove: it is the
build-only reachability path, and the link carries the real targets
(`target_btf_id` 81216 / 82853 / 82854 in every receipt), so `rule_prepare_view`
still builds a text view. Reading that load-time message as "no patch exists" was
wrong, and is corrected above.

## Running it

    python3 -m tools.jobs submit --kvm --lane CORE --memory-gib 6 -- \
      python3 experiments/usecases/agent-self-change/run.py \
      --tree /workspaces/store/trees/edit-loop-native \
      --run agent-ring-NN --repetitions 20

The guest needs `-cpu host` from `tools.kvm_guest`. Results go to
`<tree>/raw/usecases/<run>/`; the guest's `/output` returns only as
`<run>-output.tar.gz`, which is what `summarise()` reads.

### The next run to make, and what it should show

Checked against the code and the plan, not assumed -- and the first answer I
wrote was wrong, so here is the correction.

This experiment's plan uses the **`auto`** tier (all three rows of
`.../old-0/prepared/image.tsv`), and `auto` maps to `BPF_PROG_TIER_VERIFIED`
(`image_link.c:292-293`). The trampoline-forcing branch is keyed on
`entry->tier == BPF_PROG_TIER_TRUSTED` (`image_link.c:172`), so it never applied
to an `auto` row: `attach_btf_id` was already preserved through the `else if` at
`:177`. The tier change therefore does **not** by itself change what this
experiment loads -- it changes what a plan row that says `trusted` loads, and it
makes the *runtime publication* flag agree with the tier.

So the prediction is not "the sides will now diverge". What the tier change
removes is one candidate cause: before, the receipt could show a verified plan row
whose load still carried the trusted kernel flag, and a reader could not tell
whether the flag or the binding explained the absence of an effect. That
ambiguity is gone. If the sides still match on a run now, the remaining causes
are the ones the drain measurement was already built to separate -- no patch, or a
patch bound to a scope the reader is not in -- and the witness says which, because
it records whether RIP ever entered the published body.

Run it only on a booting image; 959 is the restore.

### The entry witness

Add `--witness` to arm a hardware breakpoint at the loaded body and read RIP when
a read enters it:

    python3 experiments/usecases/agent-self-change/run.py ... --witness

The guest prints the loader's own location for each loaded program
(`image-link --jit-metadata`: `jit <program> <id> <hex-address> <length>
<identity> <rc>`) to the serial port before any read; the host arms
`JitObservation` at that address, so the breakpoint is in place before the probe
opens the trace file. `witness.json` in the run folder then carries `rip`, the
16 bytes at RIP, `inside_jit` and `hardware_hit` per hit. Off by default: it
stops the vCPU, so a comparison run must not pay for it.

### Which version reaches the kernel

Since the 2026-11-15 loader change, the publication path keys
`BPF_F_TRUSTED_KERNEL` on the entry's declared tier (the plan's fourth column,
`image_link.c:292`), while the image export path keeps the one trusted load. So
an `auto` version that the verifier accepts is published with the verified flags,
and one that had to fall back to the trusted tier (the retry at
`image_link.c:739`) keeps the trusted flag. `execution_tier` in the receipt is
the kernel's own answer about which one actually loaded.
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

1. The image path loads every entry with `BPF_F_TRUSTED_KERNEL`
   (`runtime/link/image_link.c:534`), unless the run is verify-only.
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
(`ebpfos_operations_for_object`), needs `CONFIG_EBPFOS_AUTOBIND`, and is the
mechanism the next step switches on.

## Results

`results.csv` holds every run. The reliable rows are the last three, which are
the only ones whose two sides provably sat in different cgroups:

| run | scopes | entries in buffer | switched | sibling |
| --- | --- | --- | --- | --- |
| 09 | `0::/` and `0::/` | empty | 0/0 of 20 | 0/0 of 20 |
| 11 | `/switched`, `/sibling` | empty | 0/0 of 20 | 0/0 of 20 |
| 12 | `/switched`, `/sibling` | 2300/15944 | 0/0 of 20 | 0/0 of 20 |

Run 12 is the result: buffer live and wrapped (2,300 entries held of 15,944
written), the two readers in genuinely different cgroups, three functions
published and restored (`linked 3 / restored 3`, `publication_attempted true`,
`returncode 0`), and **no `[LOST EVENTS]` on either side**. A full read of the
buffer in the same run contains none either (`precheck.txt`, 2,324 lines, zero
occurrences), so the zeros describe the kernel, not a missed read.

Every earlier nonzero count came from a run whose scopes were not yet proven.
Runs 03-05 and 07 report 1-4 hits, and 07 reports them in identical
repetitions with identical counts on both sides -- which is what a comparison
between a cgroup and itself looks like. They are kept in the table because the
read shape and buffer size are what changed across them, but they are not
evidence about the two bodies.

Two harness defects had to be fixed to get here, both of which had produced
plausible-looking numbers:

- `$$` inside `( )` is the parent shell's pid in sh, bash and busybox ash, so
  both readers wrote one pid and neither joined its own cgroup. Fixed by making
  each side a child `sh -c` with `exec`, and by having the probe print
  `/proc/self/cgroup` so a failed join is visible rather than inferred from the
  absence of an error message.
- An edit that rewrote the reader deleted the buffer precheck, and run 11
  reported twenty clean zeros with an empty buffer. The precheck is back and
  prints the entries line.

## Why `struct_ops` does not cover this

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

What the runs measured is that this link publishes and restores correctly and,
on today's image, does not reach a plain function's entry (the trusted-tier
`attach_btf_id = 0` chain above). The scope argument stands on its own; the
entry-binding gap is a separate, measured fact about this image.

## Running it

    python3 -m tools.jobs submit --kvm --lane CORE --memory-gib 6 -- \
      python3 experiments/usecases/agent-self-change/run.py \
      --tree /workspaces/store/trees/edit-loop-native \
      --run agent-ring-NN --repetitions 20

The guest needs `-cpu host` from `tools.kvm_guest`. Results go to
`<tree>/raw/usecases/<run>/`; the guest's `/output` returns only as
`<run>-output.tar.gz`, which is what `summarise()` reads.
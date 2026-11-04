# Conditional NULL callers in the current ownership group

The complete current WK group is **19 ownership failures**: eleven formal
arguments or embedded members, six stored or CPU pointers, and two callback
containers. This step adds **zero admissions** and four source regression
controls; it changes no production rule. All **152 source-nullability controls
pass**. [The extract](data.csv) includes every root and its pointer formals.
No new KVM run or differential execution is claimed.

The original-image caller check confirms that a stronger non-null contract
cannot repair this group by itself. Seven of the eleven formal cases have
open assembly caller scope; three closed cases have unproved callers. The
remaining case is `has_pid_permissions`, whose task argument has the four
already established source checks. Its [preceding twenty-function comparison](../boundary-nullability-20261014/analysis.md)
gained one body and complete KVM load on its matching older image. That result
remains pending a containing WK run, and is not a new gain in this step.

In particular, original `vfs_fstatat` merges a literal NULL filename with two
name-producing calls. It returns through the descriptor-only operation when
the filename is NULL **and** the descriptor is nonnegative. A negative
descriptor with a NULL filename still reaches `vfs_statx`. Turning the earlier
NULL comparison into an unconditional non-null precondition would remove that
source input. The four new controls retain this scalar condition, test both a
direct pointer and a nullable join, and compare them with complete NULL
exclusion. The existing inference correctly refuses the partial exclusion;
no compiler correction or annotation is warranted.

The read-only C++ query uses the existing complete-image inference, including
assembly references and closed global pointer cells, then checks every
ordinary call into the nineteen selected roots. It finds the same 1,224
argument candidates in twelve rounds. Only `has_pid_permissions`' task input
and `unshare_fd`'s output address are candidates among these roots. The latter
does not describe its rejected pointer, which is reloaded from current task's
files field. No field reload or callback lifetime is established. Zero ordinary
calls into either callback are an open interface, not a vacuous all-caller
proof. The remaining work is to supply checked typed pointer producers,
preserve stored lifetimes, and describe the live enclosing callback objects.

Membership and regression readback use WK163005: U51, largest19, no U admission
loss. Its sole admission loss is assigned to V. The compiler/image differ from
the earlier scoped comparison, so neither its gain nor other diagnostic
contracts are transferred to WK163005.

Both allocator stops remain open in that run:

- `pcpu_next_md_free_region`: scalar memory access through R0, instruction76.
- `pcpu_chunk_refresh_hint`: the native `pcpu_chunk` argument is rejected as
  a pointer to a record that is not scalar-only, instruction35.

These are V's current pointer/type failures, not U loop admissions. New manual
annotations **0**, existing total **1**. No new KOperation, native binding,
kernel change, budget change, canonical IR/BTF/image copy, or whole-image
compilation batch was made.

Compressed raw evidence is `results/u-ownership-callers-20261014/`:
`source-callers-final.jsonl.gz` retains the original NULL caller and all selected
caller proofs; `source-callers.json.gz` is the initial query without replaying
closed global-cell options at individual sites, superseded by the final query.
`argument-controls.log.gz` records the host control completion.
The canonical input is `/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`.
Build [screen.cpp](screen.cpp) with LLVM18 and `-Itools/componentizer`, run it
with that input and a JSON array of the nineteen function names, then run
[report.py](report.py). The four host controls are in the existing
`test_image_nonnull_arguments.cpp`; instruction preservation and recomputation
remain checked. Raw evidence is retained.

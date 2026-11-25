# Path lookup as an eBPFOS policy component (todo item 23, system-call bullet)

Question: can a namei_ext path-view policy, which needed new hooks in a
modified kernel, be written instead as a new eBPFOS version of the
unmodified path-lookup function itself, produced by the existing component
producer, checked by item 19, and published to one scope?

Frozen inputs: kernel c6426300d8, the restored Native and images on will,
the existing producer and item 19 checker. Nothing was rebuilt except one
component version through the producer.

## 1. Policy chosen from namei_ext

namei_ext (commits 4918f88536..623fcce634) added a `cgroup/namei_ext` hook
to lookup and readdir. Its policies return PASS, HIDE, REDIRECT or
SELECT_TARGET. `select_portal` and the `ws` branch of
`agent_workspace_view` need registered lower objects (target ids) supplied
through the hook context; the unmodified kernel has no such registry. The
HIDE branch of `agent_workspace_view.bpf.c` needs none: a lookup of the
whiteout name `deleted.txt` in the agent's cgroup returns ENOENT, while other
cgroups see the file. This is W2 Agent Workspaces, namei_ext's headline
workload (AgentFS/BranchFS/YoloFS whiteouts).

Where it lives in fs/namei.c of v7.1.8: every name component of a path walk
goes through `walk_component` (inlined into `link_path_walk`), and the last
component of openat through `open_last_lookups` -> `lookup_fast_for_open`
(inlined into `path_openat`). Both call `lookup_fast` (line 1838) first, for
cached and uncached names, in RCU and ref walk, before `lookup_slow`.
`lookup_fast` is its own component in the image (object-0_13173.o), as are
`__lookup_slow`, `link_path_walk` and `path_openat`. One version of
`lookup_fast` therefore covers stat/open/access/exec and intermediate
directories. Its first statement tests `nd->last` (length 11, then bytes)
and returns ERR_PTR(-ENOENT). `may_lookup` in `link_path_walk` has already
run, and -ENOENT in RCU mode is an existing outcome (negative dentries)
released by `terminate_walk`. The rest of the body is the original.
Outside this one component: readdir listing (namei_ext also hid readdir
entries; that is `iterate_dir`/filldir), `lookup_one_qstr_excl` used by
unlink/mkdir/rename, and O_CREAT|O_EXCL, which skips `lookup_fast`.
Source: `lookup_fast.c`.

## 2. How a single component version is produced and checked here

From USECASE's case 2 (uc2-agent-self-change/will-agent-20261124):
`prepare.py` splices one C definition into the original translation unit
through a clang VFS overlay, compiles it with the unit's own Kbuild recipe,
extracts the function, binds its calls to image koperations and packages it
(`package/files.json`). Item 19 is the standalone report-only checker
`verifier.tools.componentizer.effects.sites`: `inspect` reads the ELF on the
host; `replay` normal-loads original and candidate in a guest (verify-only,
log level 15, 6 GiB, 4 vCPU); `review` compares candidate sites with the
original's. Scoped execution uses `uc1-specialized/application_cases.py
--switch-package P --switch-application build --scope-from-start`: the
package is published to the build cgroup while nginx, Redis and PostgreSQL
run in their own cgroups with the original, and it is withdrawn during the
run (before/after-withdraw byte checks). Our `prepare.py` is USECASE's
adapter with the repository-root depth and defaults changed to
lookup_fast / fs/namei.c / fs/.namei.o.cmd.

## 3. The version, its producer job and item 19

Producer job 1535 (heavy, trial 1795562737809801901) returned 0 in 13 s:
one component, program `lookup_fast`, tier auto, at
`raw/namei-lookup_fast-hide-20261124/package` beneath the edit-loop-native
tree. No kernel, Native or image was built. Receipt, preparation record,
frontend proposal and codegen log: `producer-1535/`.

The emitted eBPF begins with the policy as written: instruction 3 compares
`nd->last.len` with 11, instructions 5-27 compare the 11 name bytes, and a
match sets -2 (ENOENT) and returns; any other length falls through after
3 loads and one branch. Host item 19 `inspect` (`item19-host/`):

| Object | Bytes | eBPF insns | Writes | Unknown |
|---|---|---|---|---|
| image original lookup_fast (object-0_13173.o) | 680 | 85 | 0 | 2 |
| producer's own compile of the unmodified source | 3,496 | 437 | 48 | 26 |
| hide version | 3,704 | 463 | 48 | 26 |

The policy adds 26 instructions to what the same producer emits for the
unmodified source. The 380-instruction gap to the image original is the
producer's, not the policy's: in the image, `lookup_fast` calls the
`try_to_unlazy` and `try_to_unlazy_next` components; the frontend output
of the changed unit still calls them (`component/source.bc`), but after
single-function extraction the producer's stage passes inline them
(load.bc calls `__legitimize_mnt`, `lockref_get_not_dead`, ...).

Item 19 guest replay job 1537 (kvm, trial 1795563110576287358) returned 0
(`site-review-1537/`): the image original normal-loads `verified`
(105 insns processed) and is accepted by reflexive inheritance. The hide
version is `rejected` by the normal verifier, load_error -22, at instruction
49: `value -103079215104 makes ptr_or_null_ pointer be out of bounds`, in
the inlined `legitimize_links` loop over `nd->stack[nd->depth-1]`
(namei.c:823-826). The name-byte reads at 4-27 were accepted on that path.
The unchanged `review` then reports status rejected: the normal rejection
plus 8 new_shared_write sites (writes to nd->depth, nd->path.dentry/mnt,
nd->flags, nd->seq, nd->next_seq from inlined `drop_links`/
`try_to_unlazy[_next]`, delayed_call.h:28 and namei.c:943), and 232 pending
correspondences. All 8 writes are in inlined callee code; the policy itself
only reads `nd->last`. The version is not admitted to the verified tier.

### Second producer run: callees kept as providers

USECASE's adapter passes only the target to the producer, so the
target's static callees are inlined after extraction. Our `prepare.py`
gained `--providers`: extra functions selected for compilation as
providers while `targets` stays `[lookup_fast]` (the producer's own
documented option, "other compiled members remain providers"). Job 1549
(heavy, trial 1795563836399611771) returned 0 with
`--providers try_to_unlazy,try_to_unlazy_next`, output
`raw/namei-lookup_fast-hide-r2-20261124`. The package still holds one
component, `lookup_fast`; its load.bc calls `try_to_unlazy`,
`try_to_unlazy_next`, `__d_lookup_rcu`, `__d_lookup`, `d_invalidate` and
`dput`, the same callee set as the image original. Host inspect: 936 bytes
(117 insns) against the image original's 680 (85), writes 1 (a stack slot,
instruction 89) against 0, unknown 0 against 2 (`item19-host/
version-providers.json`, `producer-1549/`). The policy costs 32
instructions; on every lookup whose last component length is not 11 it
executes 2 of them (length load and branch). `package-verified/` is the same object with tier
`verified` in image.tsv, for a normal-load arm.

### Item 19 replay 1551: four inputs in one guest

1541 (two-input attribution replay) waited for the launcher's free-memory
condition and was killed by us unstarted; 1551 (kvm, trial
1795563935156064998) replaced it with four inputs and returned 0
(`site-review-1551/`). Normal verifier and unchanged `review`:

| Input | Normal load | Item 19 |
|---|---|---|
| image original | verified, 105 insns processed | accepted (reflexive) |
| producer's compile of unmodified source | rejected -22 at insn 23, same ptr_or_null_ offset_bounds | rejected: normal + 8 new_shared_write, 214 pending |
| hide version, inlined callees (1535) | rejected -22 at insn 49, same message | rejected: normal + 8 new_shared_write, 232 pending |
| hide version, callees as providers (1549) | verified, 166 insns processed | open: 0 failures, 68 pending (50 coverage, 18 site) |

The 1535 rejection is therefore the producer's single-function inlining of
`try_to_unlazy`, present without the policy. With the callees kept as calls
the policy version passes the normal verifier, and item 19 finds no failure.
Its 18 pending sites are original sites whose line coordinates shifted
(the replacement drops the 13-line doc comment and adds the test), plus one
new read: the 1-byte loads through `nd->last.name` at line 1839
("source/BTF/guard correspondence unresolved"). The 50 coverage entries are
unresolved memory bases/guards. Open is the same standing as USECASE's
atime version (1510 verified, site open); it is not item 19 acceptance.

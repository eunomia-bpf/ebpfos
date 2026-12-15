# Does a published extent predicate run on indirect calls?

The same three entries were verified under the safe policy in each boot.
The delayed allocation predicate ran in native code throughout global
publication. It ran in compiled code for the PID subtree and the selected
cgroup. The outside process used the native body while the cgroup
publication was still active.

## Observations

Each row below gives the number of compiled hits divided by all observed
hits. Two passes sampled the predicate, each with a different direct
reader as a control. The predicate counts agreed in both passes. The
table gives them once per pass. [All windows](results.csv) include
native and compiled observations separately.

| Active selection | Seek predicate | Write predicate | Buffer check | Foreground merge | Background merge |
| --- | ---: | ---: | ---: | ---: | ---: |
| Global | 0/126 | 0/63 | 2/2 | 186/186 | 93/93 |
| PID subtree | 126/126 | 63/63 | 2/2 | 186/186 | 0/93 |
| Inside cgroup | 126/126 | 63/63 | 2/2 | 186/186 | 0/93 |
| Outside cgroup | 0/126 | 0/63 | 0/2 | 0/186 | 0/93 |

The callback stacks include `__es_find_extent_range` and
`ext4_ext_map_blocks`, with either `ext4_llseek` or
`ext4_buffered_write_iter`. The compiled probe was on the load at
offset 51 of `ext4_es_is_delayed`. Its 64 bytes of compiled code matched
across boots. The native probe followed the corresponding load at offset
4. Direct controls sampled native offsets 3 and 5 and compiled entry
addresses. In the process and cgroup trials the background merge calls
were in worker threads. All observed calls before publication and after
rollback took native paths. Each rollback matched the publication ID
and left an empty listing.

## Setup and replay

Jobs 5609, 5610 and 5612 used revision `cd8fa88ae1`, kernel
`574c81e469d6`, four virtual CPUs and 4096 MiB. Each used a fresh
snapshot of the same backing disk. Its size and modification time stayed
unchanged. In all 20 windows, 32 delayed data and hole lookups matched,
as did 32 written blocks and 31 intervening holes. The object contained
60 instruction slots, no native payload and one operation binding
(71451 in the buffer check). Job 5614 at `7829cd93ec` rebuilt the
complete object byte for byte from the prepared tree.

From the repository root, use the matching prepared tree and built
compiler. Set `PERF` to the guest recording executable and `SLANG` to
its matching libslang.so.2 file. Use fresh output directories and
substitute the job numbers for new runs.

```sh
f=experiments/v-verifier/ext4-scoped-callbacks
t=/workspaces/store/trees/edit-loop-native
d=$(mktemp -d /tmp/vs-extscope.XXXXXXXX)
export TMPDIR="$d" PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
bash "$f/build.sh" "$t" "$d/build"
for scope in global pid cgroup; do
    .venv/bin/python "$f/run.py" "$t" "$d/build/version.o" "$PERF" "$SLANG" "$d/$scope" "$scope"
done
.venv/bin/python "$f/report.py" "5609:global:$d/global" "5610:pid:$d/pid" "5612:cgroup:$d/cgroup" > "$d/results.csv"
```

Job 5602 at `2b5cca3ead` stopped when two matching compiled names
remained after switching scopes in one boot. Jobs 5605 and 5607 at
`bb8ffb0bd5` used separate boots and sampled offset 12. The table uses
the later load probe. The offsets are specific to this image.

## Limits

The unpadded global entry uses direct call sites in
`kernel/kernel/ebpfos/function_entries.c`. The extent search invokes
the predicate indirectly. Publication alone therefore did not establish
execution on this path. The observations concern these three entries
and their callers. They establish neither full filesystem verification
nor a timing result. No trusted or livepatch retry was used.

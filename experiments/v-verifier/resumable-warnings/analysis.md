# Can a returning warning keep its original site?

Can the compiler remove the native instruction records from a returning
warning, preserve its continuation and identify the same site in two
components? Does the resulting component load under the safe policy?

## Baseline without a resident warning function

All four original loads returned `-EINVAL`. All four replacements reached
`cannot find address for kernel function bpf_ebpfos_warn_once` and processed
zero instructions. None published or ran. Each listing was empty.
The [measurements](results.csv) count all executable sections including
subprograms. They measure code size and admission only.

| Entry | Native bytes before / after | Slots before / after | Requested sites in source traversal order |
| --- | ---: | ---: | --- |
| tcp_reno_cong_avoid | 4288 / 0 | 68 / 76 | 7740, 7738, 7739, 7737 |
| cubictcp_cong_avoid | 4288 / 0 | 382 / 390 | 7740, 7738, 7739, 7737 |
| set_next_task_fair | 4288 / 0 | 299 / 307 | 1039, 1037, 1038, 1040 |
| update_rq_clock | 1072 / 0 | 62 / 63 | 963 |

## Setup

Runs 5559 and 5595 used revisions `279b63cb37` and `566de161b7`
respectively. Each used native kernel `574c81e469d6`, four virtual CPUs,
1024 MiB and one boot. Both versions used the same
bindings, members and entry point. Each publication targeted the guest
shell's PID under `safe`. The two TCP roots include the same two growth
callees. The fair entry includes its load-average subprogram.

Run from the repository root with the matching prepared tree and built
compiler binaries. The original command for run 5559 was

```sh
PYTHONPATH="$PWD" .venv/bin/python experiments/v-verifier/resumable-warnings/run.py /workspaces/store/trees/edit-loop-native /tmp/vs-resume.QK6U3fn0/checked-out
```

Run 5595 used `/tmp/vs-sites.CGyqfIjQ` for `d`. For another run,
substitute its job number in the report.

```sh
d=$(mktemp -d /tmp/vs-sites.XXXXXXXX)
export PYTHONPATH="$PWD" TMPDIR="$d" PYTHONDONTWRITEBYTECODE=1
run=experiments/v-verifier/resumable-warnings/run.py
.venv/bin/python "$run" /workspaces/store/trees/edit-loop-native "$d/paired-run"
.venv/bin/python "$run" --report 5595 "$d/paired-run" > "$d/new.csv"
```

The report reads the saved objects and guest logs without another boot.
It sums the bytes in `.bpf.native` and counts eight-byte slots in every
executable section, including `.text`. It checks each warning relocation
against a call instruction and compares its constant argument with the
request at the same position in the fixture.
The publication column comes from the guest exit status after checking
the diagnostic or the verified entry and rollback ID. To reconstruct
the first eight rows, use `--report 5559` with the saved output directory
of run 5559. This reproduced those rows byte for byte. Run 5595 matched
every field except the job number.

Before boot, the runner disassembles the clock input and checks that
the unchanged copy lowers successfully. Duplicate indices and duplicate
locations each returned 2. A missing site, changes to path, column or
owner, a terminal trap, a repeatable warning, and changes to record size,
line or format each returned 3. None of the eleven refusals emitted
bitcode. The inputs remain in `refusals/` under the output directory.

Run 5803 also checked the table boundaries against the linked start and
stop symbols. The index counts every static record, starting at zero.
Selecting the clock alone or reversing the input rows preserved index
963 on this image. A negative index and an index of 2^32 both returned
2 without output. All eight objects matched the previous run and the
guest reported the same eight load failures.

Run 5838 used the same image. Of 8,181 records, 2,499 matched the
instruction, flags and empty format. Requiring both bytes in permanent
text excluded 76 records. All 2,423 remaining records kept their original
indices and pointed into read-only data. The four objects and their four
replacements matched run 5832 byte for byte. Run 5839 also checked a
two-byte trap crossing the text boundary and both format bounds.

A separate boot (5840) tested two ext4 entries. Each replacement removed
1,072 native bytes and retained its branch. `ext4_break_layouts` requested
site 4719 and grew from 7 to 8 slots. `ext4_update_dx_flag` requested
4877 and grew from 17 to 20. Both original loads returned `-EINVAL`.
Both replacements stopped at the missing warning function.
The private archive
`results/verified-scopes/053cacab04-warning-ranges-574c81e469d6/raw.tar.gz`
contains the comparison, both boots and the additional fixture selection.
After extraction, replay the latter from the repository root with
`python3 DIR/ext.py TREE DIR/ext report` and the root on the module path.

The experiment reads the image's relative bug table and matches the full
inline chain, including file, line, column and discriminator. It accepts
only the no-message x86 warning form with flags `0x903`, a 12-byte record,
a matching source location and a unique candidate. Each call retains its
successor. The clock continues to a load and the other twelve sites to
branches. The output includes the candidate table, requests, disassembly
and guest logs.

Run 5546 stopped at a missing manifest path. Run 5547 used the complete
fair manifest and recorded the same four unresolved calls. Its positive
control published and rolled back with a matching ID. Run 5553 rejected
eleven changes to the table, location or instruction form. Run 5556
stopped before boot on the launch argument type. Run 5557 collected the
load errors but looked for the diagnostic on standard error. Run 5559
retained the separate kernel logs.

## Limits and conclusion

The thirteen calls resolve to nine candidate records. Both TCP objects
request the same four records. The indices are specific to this image.
A submitted index and source coordinates carry no authority. An approved
resident implementation must independently bind the requesting entry and
call site, enforce context restrictions, share the original once state,
and preserve reporting, taint, panic policy and normal continuation.
Other call and store checks remain in force.

The prototype removed the native payloads and preserved the continuations.
On that image the missing resident function prevented safe admission. No trusted
or livepatch retry was used.

## Resident grants and entry publication

With kernel `81f3c1f685`, run 3880 at `f33907d571` checked 42 publication
attempts in five fresh guests. Ten published under `safe` and rolled back
by ID. The other 32 failed before publication. No trusted or native retry
ran. Each attempt ended with an empty publication list. The target was a
sleeping process. These results cover admission and rollback only.

| Entry | Site indices on this build | Default | Exact grants |
| --- | --- | --- | --- |
| tcp_slow_start | 7740 | refused | verified |
| tcp_cong_avoid_ai | 7738, 7739, 7737 | refused | verified |
| _update_idle_rq_clock_pelt | 966, 967, 968 | refused | verified |

Three of the five boots omitted one grant at a time per entry. Each of the
seven refusals named the omitted owner and index. A grant to another
owner of the same site did not authorize the call. The single-site TCP
entry still published in the two boots where its grant was complete.
The warning-free control published in all five guests. All seven original
objects with native payloads failed in both full comparisons.

The idle update places its cold blocks after the main path. Its three
calls occur in object order 968, 966, 967. The check joins each call's
inline locations to the resident record and obtains its enclosing function
from the object symbol table. The other four original experiment groups
retain their ordered checks.

Granting warnings did not satisfy independent checks. The standalone
Reno entry stopped at the argument contract for `tcp_slow_start`, CUBIC
at a nullable pointer access, and the two scheduler roots at six
unverified calls. These standalone entries differ from the inlined TCP
operations table.

Run 3884 at `0a402be221` compared `update_rq_clock` alone and with the
body of `_update_idle_rq_clock_pelt` linked into the same component. Both
bodies retained their instruction bytes and relocation targets. The idle
callee changed from an import to a definition. The idle entry published
on its own. Linking it removed that call from the root's diagnostics.
The root still failed on `sched_clock_cpu` before instruction verification.
The seven attempts included two verified publications and five refusals.

Run from the project root with the prepared tree in `T` and fresh output
paths. Each boot checks the running type data and kernel notes against
the selected image. Indices must be derived again after a rebuild.

```sh
p=experiments/v-verifier/resumable-warnings
export PYTHONPATH="$PWD/$p:$PYTHONPATH"
python3 "$p/run.py" --entries "$T" "$out/entries"
python3 "$p/run.py" --replay-entries "$T" "$out/entries"
python3 "$p/run.py" --clock-pair "$T" "$out/clock"
python3 "$p/run.py" --replay-clock-pair "$T" "$out/clock"
```

## Scheduler dependencies and load calculation

Run 3896 used parent revision `9197937f0b` on compiler revision
`9329534fe0` with kernel `81f3c1f685`. Two guests checked 25 publications
against a sleeping PID. Each guest published and rolled back the control.
The fair scheduler guest also published and rolled back
`__accumulate_pelt_segments`. All three publications were verified under
`safe`. Eleven original objects with native payloads failed with EINVAL.
Their eleven lowered counterparts contained no native payload and failed
with EACCES at the verified call boundary. No trusted fallback ran.

Each step adds the next prepared source unit. The experiment checks
the manifest against the supplied definitions and retains each earlier
function's instruction bytes and relocation targets. It checks the
definition of each local call and compares the full list of rejected
calls, including repeats. A new definition can introduce more calls.

| Entry | Added source unit | Unverified calls reported |
| --- | --- | ---: |
| update_rq_clock | entry alone | 2 |
| | _update_idle_rq_clock_pelt | 1 |
| | sched_clock_cpu | 3 |
| | sched_clock | 1 |
| set_next_task_fair | entry with update_cfs_rq_load_avg | 4 |
| | __dequeue_entity | 4 |
| | __rb_erase_color | 3 |
| | __update_load_avg_se | 4 |
| | __accumulate_pelt_segments | 3 |
| | __update_load_avg_cfs_rq | 3 |
| | hrtick_start_fair | 4 |

Run 3887 omitted the co-located `native_sched_clock` definition from
the manifest. The loader stopped before kernel verification. The final
run takes the defined functions from each prepared unit. The last clock
diagnostic names `bpf_ebpfos_x86_rdtsc`. Its service is registered for
syscall programs. The component entry uses a tracing program. The final
fair diagnostics name `__do_trace_pelt_se_tp`, `__SCT__tp_func_pelt_cfs_tp`,
`__resched_curr` and `hrtick_start`. Neither scheduler root ran.

A third guest executed a verified syscall test program with the same
prepared segment calculation inlined. Its 18,198 results matched the
fixed-point calculation using the kernel's 32 decay factors. Periods
covered 1 through 2018, including the 2016 cutoff, and four large values
around the 32-bit boundary and at the top of the 64-bit range. Each period
used nine combinations of the leading and trailing contributions.
The standalone and linked segment functions had identical 264-byte
instruction bodies. Their read-only tables also matched the test program.
This measures calculation results. It does not count scheduler invocations.

All three guests matched the selected kernel notes and type data.
All 25 publication objects matched run 3892 byte for byte. The separate
test program, input records and return values matched run 3895.
Use a fresh output directory for the first command. The second checks
the retained files against the same prepared tree.

```sh
python3 "$p/run.py" --scheduler "$T" "$out/scheduler"
python3 "$p/run.py" --replay-scheduler "$T" "$out/scheduler"
```

### Does the scheduler execute the published segment calculation?

The same task alternated sleep and arithmetic for 48 iterations per
interval. Only its PID selected the verified function. The guest used
the standalone object from run 3896 without a warning or field grant.
Each boot matched the selected kernel notes and type data. Each task
produced the same arithmetic result three times.

| Run | Native before | Verified during | Entity returns during | Run queue returns during | Native after rollback |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3909 | 472 | 41 | 21 | 20 | 478 |
| 3910 | 282 | 44 | 22 | 22 | 468 |
| 3911 | 466 | 54 | 27 | 27 | 264 |

The rule reports its selector's program ID. The guest independently
matched the full function symbol to a unique registered program with
a different ID. It watched that entry and the native body together
during publication. All observed entries in that interval were verified.
Every observed entry in each interval was followed by a sample at the
return address in `__update_load_avg_se` or `__update_load_avg_cfs_rq`
on the same thread. Both direct call targets were checked against the
selected executable. This handles incomplete kernel stacks at the
compiled entry. Each rollback matched the publication ID and left
the list empty.

These are sample counts. Sampling changes scheduling and may miss
events. The counts establish execution of this leaf, without measuring
throughput or the result of a particular scheduler invocation. Both
scheduler roots remain native. The separate calculation check above
covers the returned values.

Use the retained scheduler directory and a fresh directory per boot.
The guest requires the matching x86-64 build and userland workload.
Run 3911 used parent revision `922a0fbc52` and kernel `81f3c1f685`.

```sh
python3 "$p/arrival.py" "$T" "$out/scheduler" "$out/arrival"
python3 "$p/arrival.py" "$T" "$out/scheduler" "$out/arrival" --replay
```

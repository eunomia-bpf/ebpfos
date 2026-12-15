# Can a returning warning keep its original site?

Can the compiler remove the native instruction records from a returning
warning, preserve its continuation and identify the same site in two
components? Does the resulting component load under the safe policy?

## Result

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
against a call instruction. The constant, enclosing function and source
file, line and column must match the requested sites with their original
multiplicities. Section order and basic block order can change during emission.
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

## Comparison with the resident warning function

Run 3915 used revision `53b0b2e1e9` and kernel `81f3c1f685` with
the same four pairs in one guest. The guest recorded the presence of
`bpf_ebpfos_warn_once` before loading either variant. The four original
objects returned `-EINVAL`. All four replacements reached later checks
and returned `-EACCES`. No object published or ran. All lists were empty.

| Entry | First remaining check |
| --- | --- |
| Reno | First argument of `tcp_slow_start` |
| CUBIC | Access through a possibly null pointer |
| Fair | Four unverified calls |
| Clock | Two unverified calls |

The [rows for run 3915](results.csv) include the full callee lists.
Replay with `--report 3915 DIR`, where `DIR` is the retained output
directory. For older runs without the symbol record, the first lowered
result determines which diagnostics the remaining pairs must match.
Replaying 3811 preserved all four missing-function results. Replaying
3897 and 3902 reproduced the same eight outcomes as 3915.

Run 5887 repeated the eight direct entry attempts on revision
`d46de410b0` and kernel `cf2b92bf6c1c`. It reproduced all the diagnostics
and slot counts of 3915. The original objects contained 4,288, 4,288,
4,288 and 1,072 native bytes respectively. Run 5900 used the experiment
files from `aaba198f98` on the same prepared tree and image. The eight
objects and four request files matched 5887 byte for byte.

### Separate TCP callback comparison

The [callback counters](reno.csv) are supplementary observations from
two additional boots in run 5887 on kernel `cf2b92bf6c1c`. The run used
the packager and site reader from `d46de410b0` and the [TCP fixture](https://github.com/eunomia-bpf/ebpfos/commit/72a78a76416bae65b49bbcd6fa4b72838153e8de)
from `72a78a7641`. From the repository root, with the fixture extracted
under `$d` and its `sites.py` linked to the site reader as in the
[integration report](https://github.com/eunomia-bpf/ebpfos/pull/145), run

```sh
.venv/bin/python "$d/experiments/v-verifier/resumable-warnings/granted.py" "$tree" "$d/reno"
```

The same comparison is now available in this checkout. From the
repository root, set `tree` to the prepared tree and `out` to a fresh
output path. The second command replays the two exports without booting.

```sh
export PYTHONPATH="$PWD"
p=experiments/v-verifier/resumable-warnings
python3 "$p/granted.py" "$tree" "$out"
python3 "$p/granted.py" "$tree" "$out" --replay
```

The first boot permits writes to `tcp_sock.snd_cwnd` and
`tcp_sock.snd_cwnd_cnt` and checks that the missing warning grant stops
the load. The second adds the four requested sites for the growth
callback. Replay checks the guest build notes and type data. It matches
each request to its source owner and line, then checks all four calls and
all stores in the inlined growth callback. It compares the loss window
and threshold samples against native Reno. On a clean connection,
acknowledgements can still be in flight at the middle sample, so only
the initial and final windows must match.

The fixture checks actual TCP callbacks, whose socket context differs from a
direct function argument. Each column from attachment to detachment is
a cumulative invocation count. The clean transfer grew the window from
10 to 40 segments, matching native Reno. The two readers ran once each
per loss trial. Growth ran four times on the clean connection and twice
per loss trial. The counts stayed fixed after detachment. These observations
do not count toward direct entry admission or establish warning delivery.

## Limits and conclusion

The thirteen calls resolve to nine candidate records. Both TCP objects
request the same four records. The indices are specific to this image.
A submitted index and source coordinates carry no authority. An approved
resident implementation must independently bind the requesting entry and
call site, enforce context restrictions, share the original once state,
and preserve reporting, taint, panic policy and normal continuation.
Other call and store checks remain in force.

The conversion removed the native payloads and preserved the continuations.
The earlier image lacked the resident function. With it, argument,
pointer and callee checks still prevent direct entry admission.
All three Reno callbacks ran through the TCP table with the field and
site grants. No trusted or livepatch retry was used.

## Which scheduler calls can stay inside the component?

Can the original bodies replace the two external clock targets and the
four external fair scheduling targets reported above? What calls remain
after adding the next group of available source bodies?

Run 5871 used revision `ed8a6183cb`, image `574c81e469d6`, four virtual
CPUs and 1024 MiB. One boot attempted 12 PID-scoped publications under
`safe`. The [configuration](scheduler.json) lists the groups of source inputs
and the expected call refusals with the resident function. Each row adds to the
previous row for that entry. Counts are direct call relocations, excluding
the warning function. Multiple calls to one target count separately.
The [paired rows](scheduler.csv) also list the distinct external targets.

| Case | Local calls | External calls | Warning calls after conversion | Slots after conversion |
| --- | ---: | ---: | ---: | ---: |
| clock | 0 | 2 | 1 | 63 |
| clock1 | 4 | 3 | 4 | 309 |
| clock2 | 7 | 2 | 4 | 327 |
| fair | 1 | 6 | 4 | 307 |
| fair1 | 6 | 9 | 5 | 1853 |
| fair2 | 13 | 10 | 5 | 2257 |

The first group brought all six targets into the objects. Each earlier
caller kept its original targets and call counts. After the second group
both external clock calls went to `preempt_schedule_notrace_thunk`, defined
in `arch/x86/entry/thunk.S`. Fair scheduling still had five trace targets,
two lock operations, a timer start, a time read and an asynchronous call
to another CPU. The counts describe object boundaries. They cannot tell
which external calls the kernel would admit.

Run 5861 omitted three bundled bodies from the manifests. All eight
expanded loads stopped at unlisted calls and the report failed. Run 5863
listed those bodies and checked the local targets before boot. All twelve
object files matched 5861 byte for byte. Run 5871 repeated 5863 with a
guest symbol check. Objects and measurements matched apart from the job
number. All six original loads returned `-EINVAL`. The six converted
objects contained zero native instruction bytes. The guest lacked
`bpf_ebpfos_warn_once`, so the verifier processed zero instructions.
Nothing published or ran. All listings were empty.

To repeat on that image from the repository root, use a fresh output
directory and substitute the new job number for 5871.

```sh
d=$(mktemp -d /tmp/scheduler.XXXXXXXX)
export PYTHONPATH="$PWD" TMPDIR="$d" PYTHONDONTWRITEBYTECODE=1
run=experiments/v-verifier/resumable-warnings/scheduler.py
.venv/bin/python "$run" /workspaces/store/trees/edit-loop-native "$d/paired"
.venv/bin/python "$run" --report 5871 "$d/paired" > "$d/results.csv"
```

The check matches the ordinal to its function and source location even
when the emitted order changes. For example, the idle clock body requested
966, 967 and 968 and emitted 968, 966 and 967. The three share a source
location. The object check cannot distinguish a permutation among sites
with identical locations in the same body. The earlier conversion checks
the full inline chain.

### What does the resident verifier reject after linking?

The scheduler experiment now reads each additional unit's defined
functions using the existing census reader. It combines those names
with the requested inputs before packaging. This includes local bodies
carried by more than one unit exactly once. It also checks the resulting
manifest against the entry and the targets actually defined in the
emitted object. It never adds a member on the basis of a refusal.

Run 5892 on `467c7d91c8` completed all twelve loads on `cf2b92bf6c1c`.
The report stopped at the first expanded clock case because the earlier
expectations covered only the two controls. Replaying its logs with the
expanded expectations and rerunning on `392c17a3ac` in 5897 agreed on
every field except the job number. All six manifests, twelve objects and
six request lists were byte-identical across the two runs. Each used one
boot with four virtual CPUs and 1024 MiB. The [saved rows](scheduler.csv)
include every reported unverified call with repeated targets preserved.

| Entry | Control | First group | Second group |
| --- | ---: | ---: | ---: |
| Clock, rejected calls | 2 | 3 | 1 |
| Fair, rejected calls | 4 | 7 | 7 |

The external call columns count named relocations. The verifier checks
the resolved instructions. These counts answer different questions.
For example, the second clock group has two relocations to
`preempt_schedule_notrace_thunk`. Its only reported rejection was
`bpf_ebpfos_x86_rdtsc`, the timestamp operation inside the linked clock
implementation. The second fair group exposed five trace calls,
`hrtimer_start_range_ns` and `smp_call_function_single_async`.

All six originals failed with `-EINVAL`. The six conversions carried zero
native warning bytes and failed with `-EACCES`. None published or ran.
Each list was empty. No alternate policy was attempted. Linking moved
the call boundary for both roots. Neither root reached body verification.

### Replaying the scheduler measurements

Both archives are under `results/verified-scopes/`. Extract each into a
separate directory. The last column gives the directory to pass to
`scheduler.py --report JOB DIR` relative to that extraction.

| Job | Archive | Directory |
| --- | --- | --- |
| 5861 | `6e58c8a117-scheduler-local-574c81e469d6/raw.tar.gz` | `measured` (incomplete manifests, inspect `paired/` directly) |
| 5863 | `6e58c8a117-scheduler-local-574c81e469d6/raw.tar.gz` | `complete` |
| 5871 | `6e58c8a117-scheduler-local-574c81e469d6/raw.tar.gz` | `final-run` |
| 5892 | `e4bc6e491d-resident-cf2b92bf6c1c/raw.tar.gz` | `scheduler` |
| 5897 | `e4bc6e491d-resident-cf2b92bf6c1c/raw.tar.gz` | `repeat-run` |

Packaging and replay both read the defined functions from the rebound
bitcode saved alongside each run. Replay needs no prepared source tree.

### Can fair scheduling bring the timer start into the component?

Yes. The third group links the four remaining targets with prepared
bodies from the second group's rejection log. Three other targets are
trace trampolines. The timer input also defines five private functions.
Looking up warnings by input name alone found site 1724 in
`hrtimer_start_range_ns` but missed site 1727 in `hrtimer_reprogram`.
Run 6114 stopped at the missing location before producing that pair.
Looking up all manifest members found both sites in the same image.

Run 6120 used revision `85b7b8080e`, image `2c8f409ec852`, four virtual
CPUs and 1024 MiB. All eight objects matched the corresponding objects
from run 6117 byte for byte. Removing the private location or duplicating
it under a new ordinal stopped conversion. Reversing the rows preserved
both the requests and the converted bitcode.

| Case | Members | Local calls | External calls | Warning calls after conversion | Rejected calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| fair2 | 13 | 13 | 10 | 5 | 7 |
| fair3 | 22 | 24 | 26 | 7 | 18 |

The [measurements](scheduler.csv) show why linking more bodies alone
does not establish admission. Five rejected calls now target trace
trampolines, one targets `generic_exec_single` and twelve come from the
timer paths, including two calls to `__do_trace_hrtimer_start`. The
original `fair3` had 7504 native bytes. Conversion left zero, with 2803
instruction slots. Under PID-scoped `safe` all four originals returned
`-EINVAL` and all four conversions returned `-EACCES`. Nothing published
or ran. Each listing was empty.

Paired runs use the depths shared by both roots. To repeat the fair
entry alone through its third group, use the same environment as above
and a fresh output path. For replay, `final` is the directory in
`results/verified-scopes/85b7b8080e-fair-2c8f409ec852/raw.tar.gz`.

```sh
.venv/bin/python "$run" --fair /workspaces/store/trees/edit-loop-native "$d/final"
.venv/bin/python "$run" --fair --report 6120 "$d/final"
```

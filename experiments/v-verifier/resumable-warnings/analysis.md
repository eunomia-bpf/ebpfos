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
against a call instruction and compares the count with the requests.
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
The missing resident function still prevents safe admission. No trusted
or livepatch retry was used.

## Which native records belong to the packaged functions?

An entry and its direct callees contain more warnings than the four
objects request. In the first comparison at `e423e2aa13`, the clock had
three additional records and the fair scheduler had one. All four are
in imported functions. Counting them as part of the packaged bodies
would assign those bodies warnings they do not contain.

| Entry | Own records | Direct call to a packaged function | Direct jump to a packaged function | Imported records |
| --- | ---: | ---: | ---: | ---: |
| update_rq_clock | 1 | 0 | 0 | 3 |
| set_next_task_fair | 4 | 0 | 0 | 1 |
| tcp_reno_cong_avoid | 0 | 1 | 3 | 0 |
| cubictcp_cong_avoid | 0 | 1 | 3 | 0 |

The [resident rows](resident.csv) identify the two imported owners as
`_update_idle_rq_clock_pelt` and `hrtick_start_fair`. Both TCP entries
reach the same four records. Their shared state belongs to the original
records, including across changes of entry.

Run 3811 at `64472d9af0` used the setup above with kernel `042feaa668`
(the same source tree as `eafb0c23d0`). No entry published. The four
lowered loads processed zero instructions. The original objects contained
14,664 native bytes and the replacements contained zero. Run 3818 at
`0e26eca5ac` used the same image and saved objects. The 4,997,796 bytes
of BTF read from the booted kernel matched the image section exactly.

To reproduce the table with the prepared tree and the saved run directory
from the paired test, use the following command.

```sh
PYTHONPATH=. python3 experiments/v-verifier/resumable-warnings/sites.py --compare "$tree/inputs/native.vmlinux" "$out"
```

The comparison starts with only the four entry names. It decodes one
direct call or unconditional jump from each entry in the native image
and includes the entry itself. It resolves the warning records and
function IDs before reading the objects. For these fixtures, call
relocations follow request order. The comparison checks the containing
function of each call and the multiset of requested ordinals per owner.

The table measures static relationships. It cannot establish that an
individual warning condition holds, that a particular context permits
reporting, or that a submitted object is entitled to trigger a record.
It does not follow indirect or transitive calls or grant any permission.

## Same-boot publication control

The four lowered objects still stopped at the missing resident function
with zero instructions processed. The four originals returned `-EINVAL`.
In the same guest, the ordinary `cubictcp_init` component published at the
verified tier under `safe`. It had 24 instruction slots, no native bytes
and no warning calls. The rollback ID matched the publication ID. The
listing was empty after each of the nine attempts.

| Run | Revision | Paired objects published | Ordinary control published |
| --- | --- | ---: | ---: |
| 3820 | `1862a676f7` | 0/8 | not included |
| 3822 | `1202f3ff85` | 0/8 | 1/1 |

Both runs used the conversion from `6470183f97`, the same kernel image
as run 3811, four virtual CPUs, 1024 MiB and one boot each. All eight
paired objects and all four request files matched run 3811 byte for
byte. Each guest exported BTF identical to the selected image. Each
conversion accepted the unchanged source and refused eleven altered
inputs. The [results](results.csv) keep the ordinary control separate
from both variants of the warning cases.

To repeat the paired test, set `tree` to the prepared tree and `out` to
a new output directory. Use the resulting job number for `job`.

```sh
export PYTHONPATH=.
run=experiments/v-verifier/resumable-warnings/run.py
python3 "$run" "$tree" "$out"
python3 "$run" --report "$job" "$out"
```

The comparison runs before boot and writes `resident.csv` there.
Each fixture call must match both its containing function and the
requested ordinal in order. Reading the constant stops at the start
of the function. This is a check of the emitted fixture layout.
The positive control establishes publication and rollback only.
No warning delivery or TCP callback execution was measured.

## TCP recovery with four returning calls

The full Reno table stopped at `grow_window` with an unresolved
`bpf_ebpfos_warn_once` and zero instructions processed. The active
table used the two original readers and the single exit in
`hold_window`. This measures recovery only. The growth callback
did not run under `safe`.

Runs 3826 (`b5d4170e1a`) and 3827 (`51259b9b11`) used the same
native image as run 3822. Each used one boot with four virtual CPUs
and 2048 MiB. The conversion runs before inlining the growth functions
into the TCP slot. The resulting object contained no native payload.
Its 65 growth slots included four calls, in the same order as the
ordinary Reno requests. The complete [counters](recovery.csv) cover
the clean transfer, three timeouts and detach in each run.

| First timeout in both runs | Threshold calls | Undo calls | Single exits |
| --- | ---: | ---: | ---: |
| During loss | 1 | 0 | 5 |
| After the growth refusal | 1 | 0 | 5 |
| After recovery | 1 | 1 | 7 |

All three active program IDs and counters stayed unchanged across the
refusal. The socket recovered its congestion window from 1 to 10
and its threshold from 5 to 2147483647 in each timeout. The clean
transfer held the window at 10. Each reader ran three times per boot.

To exercise the returning calls with a fresh output directory, run

```sh
PYTHONPATH=. python3 experiments/v-verifier/resumable-warnings/run.py --recovery "$tree" "$out"
```

The [original TCP experiment](../tcp-readers/analysis.md) uses the
same table and traffic with native warning records. Its command
stopped at a missing intermediate `object-arguments.bc` in this tree.
The preparation step saves the result as `load.bc`. Runs 3824
(`70bc97ed5e`) and 3828 (`51259b9b11`) used those retained inputs.
Each exercised seven individual slots per policy. The two Reno readers
loaded under `safe`, and the five CUBIC stores were refused. Six slots
loaded under `livepatch`. Its clean transfer ran the original growth
callback four times and increased the window from 10 to 40.

## Which field requests reach the growth callback?

Runs 3840 and 3841 used the recovery command above on the same native
image as run 3827. The first boot repeated the loss and recovery test
with the default policy. A second boot used the same object with
`ebpfos_safe_writes=tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt`. This
second test stopped at load and never attached a table.

Before inlining, `writes.tsv` identified seven word stores through the
first argument of two functions. Analyzing the inlined body alone left
all seven destinations unresolved because the socket pointer now comes
from the callback context. The experiment matches the original field
names and offsets to the image BTF and compares the store widths and
offset counts with the emitted instructions. It requires every store
to occur in the same surviving callback.

| Member of tcp_sock | tcp_slow_start stores | tcp_cong_avoid_ai stores | Final request (byte offset, size) |
| --- | ---: | ---: | --- |
| snd_cwnd | 1 | 3 | 1372, 4 |
| snd_cwnd_cnt | 0 | 3 | 1876, 4 |

The guest BTF matched the image section byte for byte. The final load
records in `fields/fields.csv.gz` showed two requests for `grow_window`
at function index zero with type ID 119560. Both readers had zero
requests. The object matched run 3827 byte for byte. Both boots still
stopped at the missing `bpf_ebpfos_warn_once` with zero instructions
processed. This measures request preparation. Proving the pointer base
and accepting the stores remain kernel checks.

Run 3842 repeated the original two-policy test. The clean transfer
held the window at 10 under the safe control and grew it from 10 to
40 under livepatch. Only the latter executed the growth callback.

## Do the emitted branches still return to the same operation?

Runs 3846 and 3847 used revision `62053ba7b7` and the same native image
as run 3827. The paired command and the recovery command above captured
the running kernel's notes and BTF in all three boots. The 84 bytes of
notes, including the build ID, and 4,997,796 bytes of type data matched
the corresponding sections of the selected image. The build matters
because the warning indices depend on the linked image.

For each warning in these fixtures, the comparison checks the enclosing
function, conditional opcode, comparison immediate, branch destination
relative to the continuation, and the next operation's opcode, offset
and immediate. Two fair sites save and restore a live register around
the call. The check pairs those copies and requires a single fallthrough
from the comparison through the site constant and call.

| Object | Matched branches | First operation after returning |
| --- | ---: | --- |
| Reno | 4 | Four word stores |
| CUBIC | 4 | Four word stores |
| Fair | 4 | Two doubleword loads, one doubleword store and one wide immediate |
| Clock | 1 | One word load |

The four inlined Reno sites matched the ordinary Reno paths in order.
The comparison allows different register assignments. It does not
establish register value equivalence or authorize a warning effect.
Run 3846 reproduced the eight objects and publication outcomes of run
3822. Run 3847 reproduced the callback object of run 3841. Growth still
stopped at the missing resident function before instruction verification.

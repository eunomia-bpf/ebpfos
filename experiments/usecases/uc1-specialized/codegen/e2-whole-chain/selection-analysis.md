# Selection scopes with an unchanged peer

## Question

E5 asks whether selection can really work per process and per file, with peers
unaffected and the cost reported. The operator's use case is a kernel function
per file and process combination. This measures the two scopes this image
already implements, each with a peer that keeps the original path.

## What ran

Nine boots in three cycles, three arms each, order rotated:

- `stock`: unmodified matched stock, no loader. Gives the same cells with no
  selection at all.
- `generic`: the compiled image with the private chain that has **no**
  constant-field substitution, published for the cgroup. The peer control for
  the transform.
- `specialized`: the same image with the substituted chain, published.

Each boot runs three stages. `before` and `after` are one workload process
alone. `peer` and `selected` run **concurrently**: the peer process starts
first and stays outside the cgroup while the loader publishes and runs the
selected child inside it. Every workload execution is the unchanged 1,048,576
× `pread(fd, buf, 64, 0)` on one tmpfs file, byte-checked.

All nine controller scripts returned 0; all published boots carry two receipts
with `attempted`, `published`, `restored`, tier `trusted`, program ids 8 and
18; minor faults are 32 to 34 in every cell.

The file scope is the mechanism `kernel_rule.md` describes: the choice is
cached in `file->f_op` on the open handle, separately from the shared inode,
and passing a descriptor shares that handle. So the peer's handle and the
selected handle are two files on one tmpfs and take different bodies. This
report measures that arrangement; it does not add a new selection mechanism.

## Results

Paired ratios, per-cycle median then median over three pairs.

| Comparison | Elapsed | Range | CPU time |
|---|---:|---:|---:|
| Specialized selected / stock selected | 1.0934 | [1.0490, 1.1594] | 1.0968 |
| Specialized peer / stock peer | 1.0657 | [1.0586, 1.1018] | 1.0000 |
| Specialized peer / generic peer | 1.0035 | [0.9972, 1.0869] | 0.9697 |
| Specialized selected / specialized peer, same boot | 0.9985 | [0.9831, 1.0933] | 1.0312 |
| Generic selected / generic peer, same boot | 1.1306 | [1.0868, 1.1324] | 1.0938 |
| Specialized selected / same boot before publication | 1.0781 | [0.9861, 1.1592] | 1.0625 |

Selection cost, from the loader's own cold-path record in all six published
boots: publication 50.8 to 53.4 ms, detach 13.7 to 77.4 µs. These are outside
application execution and are paid once per published handle, not per call.

## What the numbers say

**The peer is unaffected, and it pays the image cost only.** Specialized peer
against stock peer is 1.0657, the same order as the 1.0512 this lane measured
for the single-process case; against the generic peer it is 1.0035, i.e. the
two compiled arms' peers are indistinguishable. A peer that never enters the
cgroup takes the original Linux path in every arm.

**The selected process gains nothing measurable.** Within a specialized boot
the selected process is 0.9985 against its own concurrently running peer,
[0.9831, 1.0933]. In a generic boot the same comparison is 1.1306
[1.0868, 1.1324]: the generic chain is *slower* than the peer, which is the
entry-window cost this lane attributed in the previous report. Publishing the
specialized chain removes that penalty and lands level with the peer — it does
not get ahead of stock, because stock is also level with the peer while
avoiding the support image.

**Per file, the mechanism is exercised, not yet separated from per process.**
Both handles here belong to the same value of the assumption (two files with
`shmem_file_operations`), so a differing peer body cannot be produced without
a file whose `f_op` differs. That is the next measurement, and it needs a
peer file on a different file system than the selected one.

## Limits

- Three cycles, so each ratio has three pairs. The spread on a shared host is
  visible in the ranges above; treat small gaps as noise.
- The peer runs concurrently with the selected child, so its absolute latency
  includes the contention. Only within-cycle paired ratios are used.
- Instruction counts are per-boot host totals over the QEMU tree and are not
  used for these comparisons.

## Evidence

`TREE/raw/specialization/selection/sel-20261110/`: `selection.csv` (72 rows),
`selection-summary.csv`, `selection-pairs.csv`, nine boot directories with
`rows.json`, `instructions.txt`, `control.csv`, `launch.sh`, and
`publication.json` for the six published boots. Queue job 277; commit
69e687be8d with this analysis and the fixed comparison list.

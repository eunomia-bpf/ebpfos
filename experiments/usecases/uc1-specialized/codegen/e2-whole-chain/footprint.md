# The image is twice the size; this workload cannot feel it

## The unmade link

`cost-analysis.md` carries one row for image size: `.text` is 7,517,568 bytes
in Native and 15,724,576 compiled, a factor of 2.09. Every other report in
this directory measures the ratio and attributes the gap to entry windows and
register spills; none of them says whether the doubled footprint contributes.
It is worth closing, because copy volume was the audit's original explanation
for the gap and this workstream has been reporting ratios for a while without
settling it.

## The workload's working set

The chain the booted workload reaches is `__x64_sys_pread64`, `ksys_pread64`,
`vfs_read`, `rw_verify_area`, `shmem_file_read_iter` and `filemap_read`. Their
bodies and the span they occupy:

| | Functions | Address span | 4 KiB pages touched |
|-|-:|-:|-:|
| Native | 6 | 372.1 KiB | 4 |
| Compiled | 6 | 605.7 KiB | 6 |

Against 1,835 and 3,839 pages of `.text` in the two images. So of the 2,004
extra pages the compiled image adds, this chain's execution can address at
most two, and those two are adjacent to bodies it already touches.

An instruction-cache footprint argument needs the working set to be large
relative to the cache; six pages of instructions is not. So the doubled image
does not explain this workload's 4.8%, and no cache measurement is needed to
say so.

## Where the footprint does matter

It matters for what this experiment does not measure: a boot that touches many
bodies (which is what the earlier whole-image figures reflected), and the
admission cost, since the compiled image carries 30,000-odd units' worth of
code to load and bind. Both are outside this brief's target ratio.

## What this settles

The audit's hypothesis that private copies cause the gap by i-cache pressure is
not supported for this workload on these images: the chain is 4 to 6 pages
either way. The measured costs remain the three already attributed - entry
windows, register spills, and fork's address formation - with the frame
pointer and the optimization level excluded.

## Limits

- Page counts are static: the pages a body occupies, not the pages a run
  touches. With `pti=off` and no KASLR churn the distinction is small for a
  six-function chain, but it is an approximation.
- A workload that reached hundreds of bodies would need the measurement this
  note argues is unnecessary here.

## Evidence

`TREE/inputs/{native,aot}.vmlinux`: symbol runs from `llvm-nm -S`, page spans
computed from them, `.text` sizes from `size -A`.

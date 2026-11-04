# Two-bitmap scan evidence

Raw `results/proto-bitmap-and-20261013-01/` contains the selected WK
flags/cause, recorded trace caller and two-edge call path, the canonical
leaf, frozen plugins, exact C++ sources/controllers, generated objects,
separate native/BPF KVM outputs and verifier logs. The historical table is
still retained in `results/wk-history.tar.gz`, nested member
`wk-history/wk-20261012T212637Z.tar.gz`; its old standalone archive path
was retired. Reading the compacted member changes no measurement cohort.

The unrestricted original reaches the 8,193-jump limit after 147,711
processed instructions, with 1,672 total/peak states. Both returning forms
admit and execute. [measurements.csv](measurements.csv) records independent
primitive checks, the independent sixteen-call group, 334/313 processed
instructions and the unchanged 1,000,000 limit. Different verification work
does not imply a runtime speedup; no timing was measured.

All 786 original native results and observation results match the independent
bit-by-bit model. All 1,572 JIT comparisons preserve 131,080 ordered reads
and complete input images. Every pending prefix and result sentinel matches.
The extractor checks ascending paired indices, source pointer aliasing,
nonzero intersection's bit position/minimum, and the actual zero-intersection
backedges. A zero final intersection and a padding-only nonzero intersection
can both return size through different paths; their pending counts remain
distinct and correct. Thirty aliased cases check the same source memory
address twice; a separate second fixture is deliberately different.

The cut removes only the taken natural backedge after both word reads.
The initial index-zero pair is outside that loop; the resume header advances
before reading, and can finish at the extent check without another pair.
[boundaries.csv](boundaries.csv) records those actual source/clone labels,
while the README gives all eighteen record cells and status behavior.

Both KVM guests and report checks complete without retries. The image is the
existing dirty stock-verifier diagnostic image identified in the README/raw;
it differs from WK's current L1 image. Checked fixture access supplies no live
Linux bitmap authority, concurrent-memory proof or compiled runtime. The
843-path rank is overlapping WK graph reach, and the direct `kick_pool`
trace has one event. This result supplies no new whole-image admission gain.

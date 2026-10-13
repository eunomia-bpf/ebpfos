# Checked buffer forwarding

Raw: `results/v-buffer-forward-20261013/` (retained, compressed scoped inputs).
[Key CSV](FORWARDED-BUFFERS-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Forward unchanged, checked buffer/count pairs; project split source arguments to their physical ABI; keep address-only inputs scalar | Pending WK; `copy_from_bpfptr` emits with `dst arg:sz:3`, scalar source and original count | 2,048 separate-native/L1 pairs, zero differences; 2,039 distinct results |

The existing REP family covers lengths 0–64, valid private ranges, overlap,
zero-length NULL calls and non-dereferenceable address values. Three global
control bodies verify independently: 851 processed instructions, unchanged
1,000,000 limit. This is a bounded family test; originals were not loaded or
executed. Linux 7.1.8 images are `57f7ab4a0c85` and native `b068d04e3e74`;
LLVM is 18.1.3. No new KOperation or kernel change.

Four positive and twelve refusal host controls pass; existing byte-buffer
controls pass. Both scoped originals retain identical LLVM instructions and
emit. `.9709` retains its existing non-null address requirement and receives
no contract. Unknown callees, transformed counts, offsets, direct accesses,
readonly violations and lifetime tags refuse. Every call still checks the
actual extent; an independent body gains no direct-access permission.

The initial stride-65 corpus exercised only empty copies; the corrected
buffer-only corpus and final buffer/address corpus remain separately recorded.
Host setup failures are identified in compressed preparation notes. WK
`212637` contains neither this candidate nor the queued container image;
its four earlier pointer/scalar repairs remain admitted. New original gains
require WK's next containing full run.

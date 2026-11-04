# Retired alternative records leave executable references behind

Replacing a native function removes its `.altinstructions` rows, but the
corresponding `.altinstr_replacement` and `.altinstr_aux` bytes can still
contain relocations into that function's displaced instructions. The final
link correctly rejects those live-looking references. Removing only the
metadata row does not retire the alternative code.

Use the alternative record's replacement extent and Linux's
`.discard.annotate_data` special-entry boundaries. Retire an extent only
when no retained code, data or alternative references it. Follow resolved
local branches and auxiliary fallthrough with the upstream x86 decoder;
retaining one entry must retain the entries it reaches. Shared alternatives
and escaped addresses stay live. Erase retired bytes without moving retained
ones, then remove their relocations and associated patch records. No
instruction on an executed call path changes.

The A3b full prepared-image link first stopped in `.altinstr_replacement`
and then `.altinstr_aux`. These generic rules let it reach normal modpost
and subsequently KVM, where separate boot defects remained. The raw failures
are `results/aotbisect-a3b/pass2/` and `pass3/`; the later guest output is in
`pass9/`. The no-replacement control in `identity-retry/` boots and matches
native. Host controls also retain shared alternatives and execute retained
auxiliary branch chains. These results establish the observed link repair,
not correctness of all possible native alternative graphs.

The October 30 shared-source inline-assembly AOT control exposed the same
problem in `.fixup`: retiring `__ex_table` left its fixup jump into the
displaced body. Exception entry points now bound candidate ranges in the
same retirement module. Anonymous side sections reached from displaced code
use the same reference closure; independently visible entries and retained
code/data references keep them live. Decoded in-place fallthrough is required.
Collect Linux's annotated entry boundaries before whole-section candidates:
the reverse order conservatively kept an entire `.altinstr_aux` section and
regressed its existing partial-retirement control. The corrected focused
units and real native/AOT KVM results are in the
[C6 report](../../experiments/p-compiler/c6/analysis.md), with the initial unit
failure retained in `results/asm/side-code-unit.log`.

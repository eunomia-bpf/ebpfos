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

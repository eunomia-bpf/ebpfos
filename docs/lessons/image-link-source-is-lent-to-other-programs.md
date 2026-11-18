# `image_link.c` is compiled into three programs, not one

## What happened

On 2026-11-18 a cleanup commit (`53e0fb3778`) removed three file-scope statics
from `runtime/link/image_link.c` — `verification_only`, `verify_trusted`,
`publishing` — after `grep` showed nothing in that file assigns them. A build of
the `image-link` binary confirmed it: `objcopy -O binary --only-section=.text`
was byte-identical before and after, because every removed branch was
always-true or always-false and the compiler had already folded it.

`image-export` was broken by the same commit. `runtime/aot/image_export.c` does
`#include "../link/image_link.c"` at line 6 and sets all three statics itself
(`verification_only` at 531, 534, 537, 542; `verify_trusted` at 87, 96). The
first compile failed:

```
image_export.c:59: error: 'verification_only' undeclared (first use in this function)
image_export.c:87: error: 'verify_trusted' undeclared
```

`runtime/aot/native_result_control.c` and
`runtime/tests/program_context_check.c` include the same file, so three
programs share that source. A byte-identical `.text` proves what one program
emits; it says nothing about the other two.

## What to do

- Before deleting or rewiring a static in `image_link.c`, find every translator
  unit that includes it:

  ```
  grep -rn 'include.*image_link.c' runtime/
  ```

  Today that is `image_export.c`, `native_result_control.c` and
  `program_context_check.c`.
- Build all of them, not just `image-link`. Each needs different link inputs
  (`native_result_control.c` links a BPF object for `native_result_case`).
- `publishing` really is assigned nowhere, in any of the three, so it is the
  only one of the three that was genuinely constant — and even it is read as a
  constant condition by `image_export.c`'s included copy, so removing it still
  changes that program's source.

The removal was restored in `78f2e6f5b5`; no measured number moved, since
`image-export` had not been rebuilt inside the broken window (`job 1502`'s log
contains no compile error).
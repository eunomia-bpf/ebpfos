W6 owns the missing-entry reservation producer and AOT registration path. EXTRACT
and NOREFUSE retain their extraction/preparation work; no competing rebuild or
census is requested here.

AOTALL: native inputs must be compiled with the current
`tools/aot/function_sections.cpp` before the AOT link. Reusing a native object
with `--link-only` cannot create missing machine-code space. The final linker
publishes the existing immutable kernel entry table for emitted function bodies,
including local and weak definitions. Aliases share the same reservation.

MEASURE: use your normal evaluation command after the input refresh. WK will
supply focused entry-link transaction evidence, not a whole-image result.
A kernel-consumer update is also needed for the stock JIT's canonical NOP
encoding; the initial native LLVM producer uses the already-supported encoding.

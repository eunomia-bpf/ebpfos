# Function sections must keep Linux's init classification

Clang's `-ffunction-sections` leaves functions explicitly placed in
`.init.text` grouped together. AOTLINK's compiler pass separates them into
`.init.text.<function>`. The kernel linker already places those sections in
the normal init range, but the first full build exposed two other readers
which recognized only the exact `.init.text` name: modpost's exception-table
allowlist and objtool's boot-only retpoline classification.

Both readers now accept the same section family. Adding the modpost pattern
also exhausted its fixed allowlist array, which Clang rejected with an
excess-initializers error; its capacity was increased. The original native
warnings and failed follow-up remain in `results/aotlink-a2/native-build.log`
and `results/aotlink-a2/identity-build.log`.

The change preserves init lifetime and normal checking. It does not establish
that JIT code booted. [AGENTS.md](../../AGENTS.md) owns the execution-evidence
rule, and [the AOT tools](../../tools/aot/README.md) describe the link step.

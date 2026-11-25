# component-733 (operations:sys_call_table): one attribute blocks the merge

Question: why does composing the `operations:sys_call_table` component fail
with `component unit ABI mismatch: entry_program_address`, and what exactly
differs?

This is a read-only diagnosis of compiled products that already exist. Nothing
was rebuilt, and no kernel, image or Native product changed.

## Where it fails

`.../raw/final-real-components/loop/{baseline,candidate}/component-733/`:

- `compose.log` ends with `component unit ABI mismatch: entry_program_address`
  and `{"event": "end", "returncode": 1}`.
- `compose.pipeline-bug.json`: `stage: compose`, `outcome: pipeline_bug`,
  `error: CalledProcessError`, `returncode: 1`.
- The component is `operations:sys_call_table`; `members.txt` has 1,484
  entries, each mapping to its own compiled unit in `units.tsv`.

The failure is the linker's strict check for a merged pair,
`tools/componentizer/component_link/link.cpp:632` (`sameABI`, defined at
line 161, comparing `ABIAttributes` at line 61).

## What actually differs

`entry_program_address` has exactly one source definition,
`kernel/kernel/ebpfos/function_entries.c:109` (`static int ...`). Three
compiled units mention it:

| unit | mention | signature as compiled |
|---|---|---|
| `units/0_14835/lowered.bc` | `define` | `dso_local fastcc void @entry_program_address(ptr, i1 noundef, ptr, ptr)` |
| `units/0_13935/lowered.bc` | `declare` | `dso_local fastcc void @entry_program_address(ptr, i1 noundef zeroext, ptr, ptr)` |
| `units/0_434/lowered.bc` | `declare` | `dso_local fastcc void @entry_program_address(ptr, i1 noundef zeroext, ptr, ptr)` |

Everything matches except one parameter attribute: the **definition lacks
`zeroext` on the `i1` (bool) parameter that both declarations carry**.
Calling convention (`fastcc`), return type (`void`), parameter count and
types, `unnamed_addr` and `align 16` are identical. `sameABI` compares
`Attribute::ZExt`, so this pair cannot pass.

The return type is not the problem: the source declares `int`, but both the
definition and the declarations compile to `void`.

## Why the existing adapter does not cover it

`tools/componentizer/component_link/import_abi.h:350`
`normalizeArgumentExtensions` handles exactly this attribute class, but only
in one direction: line 372 requires the *declaration* to have the extension
(`!left.hasAttribute(kind)` returns false otherwise), and it only **removes**
it. It cannot add `zeroext` to the definition, and it never matches
"definition lacks, declaration has" from the definition's side.

The adapter is also reached only on the declaration/definition import path
(`link.cpp:591-621`, where the return value of `adapt` is ignored), while the
hard failure comes later from the merge check at `link.cpp:632`.

## The narrow fix

Removing `zeroext` from the declaration is the conservative direction: a
caller that zero-extends still satisfies a callee that assumes nothing, while
the reverse would not hold. Three options, narrowest first:

1. At `link.cpp:632`, when `sameABI` fails and one side is a definition while
   the other is a declaration, run `compiled_import::adapt` (which erases the
   declaration's extension) and re-check before failing.
2. Emit the declaration's extension attributes on the definition body in the
   unit compiler, so both sides agree by construction.
3. Extend `normalizeArgumentExtensions` to also cover the definition side.

No verifier, kernel, image or Native change is involved. The component is the
only consumer of this path that currently fails.

## Reproduction

```sh
d=/workspaces/store/trees/edit-loop-native
for u in 0_14835 0_13935 0_434; do
  llvm-nm-18 $d/units/$u/lowered.bc | grep entry_program_address
  llvm-dis-18 $d/units/$u/lowered.bc -o - | grep -m1 '@entry_program_address('
done
```

## Job 1636: the re-production, and what it leaves

Job 1636 (`component-composition/prepare.py` with
`final-real-applications/component-variant.json`, same-source
unroll-count-4 control) ran 07:07:55-07:53:46 UTC and returned 0. It produced
both versions in full:

| version | components | members | private members | entry points | compose failures |
|---|---:|---:|---:|---:|---:|
| baseline | 741 | 2,704 | 2,171 | 1,278 | 1 |
| candidate | 741 | 2,704 | 2,171 | 1,278 | 1 |

The single failure in each version is the same one:
`component-733`, `stage: compose`, `component unit ABI mismatch:
entry_program_address` (baseline at 07:27:28, candidate at 07:52:13). Both
versions resolve the symbol to the same unit, `units/0_14835/lowered.bc`, so
the cause is byte-for-byte the one above, not a version-specific regression.

So the re-production is complete and consistent: 740 of 741 components
compose in each version, the unroll-count-4 control changed executable code,
and one component — the whole system-call table, 1,484 members — waits on one
missing `zeroext` on one parameter. No component was skipped and no other
failure was hidden.

## Limits

- One component and one symbol; other components may hit the same class via a
  different attribute. The class, not the symbol, is the finding.
- The 1,484 members of this component remain outside a composed component
  until the pair merges.

# Complete paper draft

## Build

Uses the official USENIX template `usenix-2020-09.sty`, with pdfLaTeX, BibTeX, TikZ and pgfplots.

```sh
make
```

## Layout

- `main.tex`: title, abstract, section order. `Tessera` is a placeholder system name, set by `\sys`; the call requires a name different from any public one.
- `numbers.tex`: published rung numbers, with their sources.
- `sections/`: one file per section. Comments at the top of each evaluation subsection name the source records.
- `references.bib`: each entry says whether it was checked or recalled from memory. Recheck all of them, and read Plugsched, KFlex, PROTEOS, Kitsune and Hayden et al. before citing them.

## TODOs

Every `\todo{...}` prints in bold in the PDF. They mark results that do not exist yet. No number was invented for them. The main ones:

- Rung 3 and rung 4 verdicts and numbers; final numbers from one clean commit.
- Whole-image live replacement and the runtime path.
- The final whole-image verified share.
- A controlled final performance run, the frame change before and after, and view switching on a PCID host.
- Whether specialization wins anywhere (M8), and admission counts on the 103 fix pairs (M9).
- The audit that decides whether "unmodified" holds: which of the 256 changed kernel files alter existing C function bodies.

## What to check when rewriting

- The argument rests on three decisions in the introduction. The first two pages are what an early review round may read.
- Tiers stay apart in every sentence. A safety claim covers only the verified tier, and "verified" depends on the six options in the safety section.
- Admission catches bugs, not malice, and a scope is not an isolation boundary.

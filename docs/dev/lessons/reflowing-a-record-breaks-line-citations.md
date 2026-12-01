# Reflowing a record breaks the citations that name its lines, and buried quotes leave with their host

Moving or cleaning text in a record file that other documents cite has two
traps, and a "did any line disappear?" check catches neither.

**Blank lines carry line numbers.** On 2026-11-20 the CORE workstream moved 55
maintainer paragraphs out of `docs/user-instruction.md` to satisfy a rule that
the file hold maintainer words only. The first attempt rebuilt the file from a
filtered list of non-blank lines, so runs of blank lines collapsed. No content
was lost, every check passed, and the file was still wrong: the maintainer's
original story had sat at line 9 and now sat at line 7, and two documents cite
it by line -- `docs/idea-story.md` ("verbatim, docs/user-instruction.md lines
9-29; never edited") and `docs/paper/experiments.md` (the 2026-11-09 main-line
quote). Both pointed at the wrong text with no error anywhere.

The repair is to make the edit a pure range deletion from an untouched copy:
delete the paragraphs and nothing else, so every line before the first deletion
keeps its number. Verified afterwards by diffing lines 9-29 against the
pre-change commit, and again after the later integration, since another workstream
edits the same file.

**A quote can hide inside someone else's paragraph.** Deleting whole paragraphs
takes whatever they contain. Two operator sentences lived inside maintainer
plans, one as a quotation (`Earlier maintainer decision`) and one glued onto a
maintainer message in a single quote block, so one block held two speakers:
the maintainer's sentence about the node-disk guard and the maintainer's
question about compile units. Both operator sentences were restored as their
own quotes beside their siblings.

Order that avoids both: split mixed paragraphs first and confirm the maintainer
lines independently; then delete ranges from a pristine copy; then check the
citations that name line numbers, not just the line count. Grep for the file
name plus `lines` before and after any restructuring, and diff the cited range
against the previous commit rather than trusting that the count held.

Measured 2026-11-20 in `docs/user-instruction.md`: 55 paragraphs, 190 lines,
2026-10-10 through 2026-10-28; 258 operator quote lines preserved; the only
line differing from the original was the plan whose embedded operator sentence
was split out, with both halves present.
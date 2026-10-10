# A file mapping did not freeze the ELF bytes being validated

MAP_PRIVATE is not an immutable read snapshot of a concurrently changeable file. Validation and subsequent instruction extraction need the same stable buffer.

## What happened

On 2026-08-15 [commit 5226f327](https://github.com/eunomia-bpf/ebpfos/commit/5226f327) replaced mmap-backed ELF reading with a privately allocated full read, checking regular-file size, retrying EINTR and refusing early EOF. Both validation and load preparation then used that buffer. The diff demonstrates the addressed race surface; no observed exploit or concurrent mutation experiment is claimed.

## Root cause

Inference from the diff: the old loader could inspect a mapped backing file whose content or length changed while it parsed/extracted bytes. The private buffer fixes stability after acquisition, not authenticity of arbitrary input.

## Options and trade-offs

A mapping reduces copy cost but retains backing-file mutation hazards. A private read uses memory proportional to ELF size and requires complete-read handling, while giving the parser one stable subject. Signatures alone do not freeze bytes; redundant image identity gates do not repair this race. The stock verifier must still check the actual loaded instructions, and no throughput result was measured.

## Decision and rule location

[Design compiled loader/P8](../design.md) owns ordinary load preparation; [AGENTS.md](../../AGENTS.md) prohibits redundant gates. Stable parser input protects a real safety property without authorizing the retired private loader.

## Notice it early

Change/truncate backing input during parsing as a negative control and verify one owned buffer feeds every parser/load step. Distinguish a complete read from a coherent externally authenticated snapshot.

# A file mapping did not freeze the ELF bytes being validated

MAP_PRIVATE is not an immutable read snapshot of a concurrently changeable file. Validation and subsequent instruction extraction need the same stable buffer.

## What happened

On 2026-08-15 [commit 5226f327](https://github.com/eunomia-bpf/ebpfos/commit/5226f327) replaced mmap-backed ELF reading with a privately allocated full read, checking regular-file size, retrying EINTR and refusing early EOF. Both validation and load preparation then used that buffer. The diff demonstrates the addressed race surface; no observed exploit or concurrent mutation experiment is claimed.

The complete [historical loader source](https://github.com/eunomia-bpf/ebpfos/blob/5226f327f512f210c6fa0e37e20a0f1d4a09097b/cmd/ebpfos-elf.c) makes the repaired boundary precise. It opens once with `O_CLOEXEC`, gets the size from that descriptor, accepts only a nonempty regular file with a size representable by `size_t`, allocates that size and loops until it has read that many bytes. Interrupted reads retry; a zero read before completion returns `EIO`. Failure cleanup preserves the original errno while freeing the buffer and closing the descriptor. ELF validation and map-relocation parsing read that allocation; the program section is copied into a second owned instruction array. A larger verifier-log retry reuses that instruction array rather than reopening the ELF. These are source observations, not a newly executed mutation test.

## Root cause

Inference from the diff: the old loader could inspect a mapped backing file whose content or length changed while it parsed/extracted bytes. The private buffer fixes stability after acquisition, not authenticity of arbitrary input. Inference from the [read loop](https://github.com/eunomia-bpf/ebpfos/blob/5226f327f512f210c6fa0e37e20a0f1d4a09097b/cmd/ebpfos-elf.c): there is no final size recheck or exclusion of concurrent writes. Growth can leave only the initial-size prefix in the buffer, and writes between reads can produce bytes from different file states. The early-EOF check detects incomplete acquisition; it does not establish coherence of every complete acquisition.

## Options and trade-offs

A mapping reduces copy cost but retains backing-file mutation hazards. A private read uses memory proportional to ELF size and requires complete-read handling, while giving the parser one stable subject. Signatures alone do not freeze bytes; redundant image identity gates do not repair this race. The stock verifier must still check the actual loaded instructions, and no throughput result was measured. The [source](https://github.com/eunomia-bpf/ebpfos/blob/5226f327f512f210c6fa0e37e20a0f1d4a09097b/cmd/ebpfos-elf.c) also holds the ELF allocation and copied program section at the same time, so memory cost includes both as well as the verifier log. A final metadata check could detect some changes but would not itself freeze file contents; producer-controlled publication or an immutable supplied buffer could address acquisition coherence, with extra protocol effort. Those alternatives were not tested in this commit.

## Decision and rule location

[Design compiled loader/P8](../../docs/design.md) owns ordinary load preparation; [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits redundant gates. Stable parser input protects a real safety property without authorizing the retired private loader. The [contemporary design](https://github.com/eunomia-bpf/ebpfos/blob/5226f327f512f210c6fa0e37e20a0f1d4a09097b/docs/design.md) still used native Linux migration scaffolding. Today this lesson applies to the compiled loader using the libbpf C API; it does not restore that architecture or add an admission identity gate.

## Notice it early

Change/truncate backing input during parsing as a negative control and verify one owned buffer feeds every parser/load step. Distinguish a complete read from a coherent externally authenticated snapshot. For a future negative control, distinguish truncation during acquisition (`EIO` when it causes early EOF), malformed captured ELF (`ENOEXEC`), and actual `BPF_PROG_LOAD` refusal, using the [historical error paths](https://github.com/eunomia-bpf/ebpfos/blob/5226f327f512f210c6fa0e37e20a0f1d4a09097b/cmd/ebpfos-elf.c) as the diagnostic comparison. These are suggested controls, not historical guest verdicts.

RT's [BusyBox accounting comparison/CSVs](../archive/experiments/rt-component-runtime/vm-analysis.md)
measures the same acquisition-coherence limit on mutable map state. Raw run
`05` completes all 288 source calls and 176 logged states match native, but
two earlier controller checks fail: the map copy reads old counter fields
and then a newer readiness field while workers finish writing. A completed
copy is stable after acquisition, but need not describe one earlier instant.
Run `06` uses readiness only to establish that both writers are parked, then
collects a fresh complete state. Native readiness polling is atomic. All
checks then pass; this controlled pause is not a general concurrent snapshot
protocol or a reason to add an unrelated metadata gate.

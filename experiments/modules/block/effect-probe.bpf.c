// SPDX-License-Identifier: GPL-2.0
/* Admission probe for the typed block effects; it is not a brd component. */
typedef unsigned int u32;
typedef unsigned long long u64;
typedef long long s64;
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))

struct frame {
	u32 version, flags;
	u64 method_id, object_id;
};
struct segment {
	u64 byte_offset;
	u32 bytes, opf;
};

extern int bpf_ebpfos_effect_bio_peek(u64, void *, u32) __ksym;
extern s64 bpf_ebpfos_effect_bio_read(u64, void *, u32) __ksym;
extern s64 bpf_ebpfos_effect_bio_write(u64, const void *, u32) __ksym;
extern s64 bpf_ebpfos_effect_block_read(u64, u64, void *, u32) __ksym;
extern s64 bpf_ebpfos_effect_block_write(u64, u64, const void *, u32) __ksym;

SEC("syscall")
int m1_block_effect_probe(struct frame *frame)
{
	struct segment segment = {};
	char word[8] = {};
	int available = bpf_ebpfos_effect_bio_peek(frame->object_id,
						&segment, sizeof(segment));

	if (available <= 0)
		return available < 0 ? 1 : 0;
	if (segment.bytes < sizeof(word))
		return 1;
	if (frame->flags & 1) {
		if (bpf_ebpfos_effect_bio_read(frame->object_id, word,
						       sizeof(word)) != sizeof(word))
			return 1;
		return bpf_ebpfos_effect_block_write(frame->object_id,
				segment.byte_offset, word, sizeof(word)) !=
				sizeof(word);
	}
	if (bpf_ebpfos_effect_block_read(frame->object_id,
				segment.byte_offset, word, sizeof(word)) !=
				sizeof(word))
		return 1;
	return bpf_ebpfos_effect_bio_write(frame->object_id, word,
						     sizeof(word)) != sizeof(word);
}

char LICENSE[] SEC("license") = "GPL";

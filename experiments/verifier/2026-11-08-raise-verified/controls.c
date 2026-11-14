// SPDX-License-Identifier: GPL-2.0-only
/* Actual pointer facts cross an integer-shaped global-call interface.
 * Unsafe variants are load-only: the normal verifier must reject them.
 */
#define SEC(name) __attribute__((section(name), used))
#define NOINLINE __attribute__((noinline))

#ifdef SOURCE_ORIGIN_FACTS
/* Facts only: transport unchanged assembly; altered inputs and truncation
 * must not borrow the original's unchecked-pointer precondition. */
NOINLINE long source_origin(unsigned long raw)
{
 unsigned long address;
 __asm__(ORIGIN_ASM : "=r"(address) : "r"(raw + ORIGIN_OFFSET));
 return *(volatile long *)(ORIGIN_NARROW ? (unsigned int)address : address);
}
#else
#if CASE >= 6
NOINLINE long read_word(volatile long *raw)
{
#if CASE == 7
	*raw = 7;
	return 0;
#else
	/* Observe the spill without returning its stack address. */
	(void)*raw;
	return 0;
#endif
}
#else
NOINLINE long read_word(long raw)
{
#if CASE == 2
	return ((volatile long *)raw)[1];
#elif CASE == 4
	*(volatile long *)raw = 7;
	return 0;
#elif CASE == 5
	return *(volatile long *)raw + 1;
#else
	return *(volatile long *)raw;
#endif
}
#endif
#if CASE == 5
NOINLINE long nested_word(long raw)
{
	return read_word(raw);
}
#endif
#if CASE >= 8
NOINLINE unsigned long probe_index(volatile long *raw, unsigned long n)
{
	(void)*raw;
	return n & (CASE == 8 ? 7 : 255);
}
#endif
#if CASE >= 12
/* CO-RE supplies actual Native offsets; the helper supplies the capability. */
struct hlist_node {
	struct hlist_node *next;
	struct hlist_node **pprev;
};
struct fs_struct { int users; } __attribute__((preserve_access_index));
struct task_struct {
	unsigned int __state, saved_state;
	void *stack;
	struct hlist_node pid_links[4];
	struct fs_struct *fs;
} __attribute__((preserve_access_index));
#endif
#if CASE >= 17
static NOINLINE long private_word(volatile long *raw)
{
	if (!raw) return 0;
	unsigned long n = ((unsigned long (*)(void))5)();
	return raw[n & (CASE == 17 ? 1 : 0)];
}
#endif
#if CASE >= 27
/* The origin of an address word must travel only through a full 64-bit copy
 * and 64-bit address arithmetic; every other transformation makes it a
 * value. Each case reads a kernel word and applies exactly one of them. */
static NOINLINE long address_word(struct fs_struct *fs)
{
	volatile long *word = (volatile long *)__builtin_preserve_access_index(&fs->users);
	unsigned long address = (unsigned long)*word;

#if CASE == 27
	return *(volatile long *)address;          /* plain 64-bit copy */
#elif CASE == 28
	return *(volatile long *)(unsigned int)address;  /* MOV32 */
#elif CASE == 29
	return *(volatile long *)(long)(int)address;    /* sign extension */
#elif CASE == 30
	return *(volatile long *)(-address);            /* negate */
#elif CASE == 31
	return *(volatile long *)__builtin_bswap64(address); /* byte swap */
#else
	return *(volatile long *)(address + 8);         /* 64-bit add */
#endif
}
#endif
#if CASE >= 25
/* Case 26 is the original that tests the field; case 25 is a changed
 * version that reads it without the test. */
NOINLINE long fs_users(struct task_struct *task __attribute__((btf_decl_tag("arg:untrusted"))))
{
	struct fs_struct *fs = __builtin_preserve_access_index(task->fs);
#if CASE == 26
	if (!fs) return 0;
#endif
	return __builtin_preserve_access_index(fs->users);
}
#endif
SEC("syscall") int context_control(void *context)
{
	volatile long value = 7;
#if CASE >= 27
	struct task_struct *origins = ((struct task_struct *(*)(void))158)();
	return address_word(__builtin_preserve_access_index(origins->fs));
#elif CASE >= 25
	return fs_users(((struct task_struct *(*)(void))158)());
#elif CASE >= 20
#if CASE == 23
	return *(volatile long *)((unsigned long (*)(void))5)();
#else
	struct task_struct *task = ((struct task_struct *(*)(void))158)();
	struct fs_struct *fs = __builtin_preserve_access_index(task->fs);
#if CASE == 24
	if (!fs) return 0;
#endif
#if CASE == 22
	/* Reuse the same pointer after option B promotes it on the first read.
	 * Both header-exceeding reads need the existing probe load mode. */
	long first = ((volatile long *)fs)[1024];
	long second = ((volatile long *)fs)[1025];
	return first + second;
#else
	return __builtin_preserve_access_index(fs->users);
#endif
#endif
#elif CASE >= 17
	/* Keep the address choice as pointer spills. LLVM can turn a plain
	 * pointer/NULL select into integer AND, which tests a different ABI. */
	volatile long *volatile selected = 0;
	if (((unsigned long (*)(void))5)() & 1)
		selected = &value;
	volatile long copied = private_word(selected);
#if CASE == 19
	return copied + *(volatile long *)((unsigned long (*)(void))5)();
#else
	return copied;
#endif
#elif CASE >= 12
	struct task_struct *task = ((struct task_struct *(*)(void))158)();
#if CASE >= 14
	struct hlist_node *links = __builtin_preserve_access_index(&task->pid_links[0]);
	unsigned long n = ((unsigned long (*)(void))5)();
	struct hlist_node *next = links[n & (CASE == 15 ? 7 : 3)].next;
#if CASE == 16
	return next->next != 0;
#else
	return next != 0;
#endif
#elif CASE == 12
	void *address = __builtin_preserve_access_index(&task->__state);
#else
	void *address = __builtin_preserve_access_index(&task->saved_state);
#endif
#if CASE < 14
	unsigned long bits = *(volatile unsigned long *)address;
#if CASE == 13
	/* Option A may read scalar bits across a nominal field boundary.
	 * Those bits still supply no pointer capability for a later load. */
	return *(volatile unsigned long *)bits;
#else
	return bits;
#endif
#endif
#elif CASE >= 10
	long volatile alias = (long)&value;
#if CASE == 10
	volatile unsigned char bytes[8] = {};
	/* Retain ADD rather than LLVM's aligned-base OR combination. */
	unsigned long volatile base = (unsigned long)bytes;
	return *(volatile unsigned char *)(base + ((unsigned long)alias & 7));
#else
	return *(volatile unsigned char *)((unsigned long)alias & 4095);
#endif
#elif CASE >= 8
	volatile unsigned char bytes[8] = {};
	long volatile alias = (long)&value;
	unsigned long n = ((unsigned long (*)(void))5)();
	return bytes[probe_index(&alias, n)];
#elif CASE >= 6
	/* Matching byte-memory interfaces must use actual reads and writes. */
	long volatile alias = (long)&value;
	read_word(&alias);
	return *(volatile long *)alias;
#elif CASE == 1
	/* The compiler must retain a real spill/reload of the pointer bits. */
	long volatile alias = (long)&value;
	return read_word(alias);
#elif CASE == 3
	return read_word(7);
#elif CASE == 4
	value = 0;
	read_word((long)&value);
	return value;
#elif CASE == 5
	return nested_word((long)&value);
#else
	return read_word((long)&value);
#endif
}
char LICENSE[] SEC("license") = "GPL";

#endif /* SOURCE_ORIGIN_FACTS */

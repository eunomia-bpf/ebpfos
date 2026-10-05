// SPDX-License-Identifier: GPL-2.0-only
/* A route fixture: extra retry work, followed by the unchanged PELT arithmetic. */
typedef unsigned long long u64;
typedef unsigned int u32;
#define SEC(name) __attribute__((section(name), used))

struct {
	u64 entry_calls;
	volatile u64 progress;
} stats SEC(".data");
const volatile u64 limit = 129;
static const u32 decay[] = {
	0xffffffff, 0xfa83b2da, 0xf5257d14, 0xefe4b99a, 0xeac0c6e6, 0xe5b906e6,
	0xe0ccdeeb, 0xdbfbb796, 0xd744fcc9, 0xd2a81d91, 0xce248c14, 0xc9b9bd85,
	0xc5672a10, 0xc12c4cc9, 0xbd08a39e, 0xb8fbaf46, 0xb504f333, 0xb123f581,
	0xad583ee9, 0xa9a15ab4, 0xa5fed6a9, 0xa2704302, 0x9ef5325f, 0x9b8d39b9,
	0x9837f050, 0x94f4efa8, 0x91c3d373, 0x8ea4398a, 0x8b95c1e3, 0x88980e80,
	0x85aac367, 0x82cd8698,
};

#ifdef MEMORY_STATE
struct {
	int (*type)[6]; /* BPF_MAP_TYPE_PERCPU_ARRAY */
	int (*max_entries)[1];
	u32 *key;
	u64 *value;
} loop_state SEC(".maps");
static void *(*lookup)(void *, const void *) = (void *)1;

__attribute__((noinline)) void retry(volatile u64 *progress)
{
	*progress = ~0ULL;
	do {
		++*progress;
		stats.progress = *progress;
	} while (*progress + 1 < limit);
}
#else
__attribute__((noinline)) void retry(void)
{
	u64 n = 0;
	do {
		stats.progress = n;
		++n;
	} while (n < limit);
}
#endif

static __attribute__((always_inline)) u64 decay_load(u64 value, u64 periods)
{
	if (periods > 32 * 63)
		return 0;
	value >>= periods / 32;
	return value * decay[periods % 32] >> 32;
}

SEC("raw_tracepoint") int step_entry(u64 *args)
{
	u64 periods = args[0];
	u32 first = args[1], last = args[2];
	__sync_fetch_and_add(&stats.entry_calls, 1);
#ifdef MEMORY_STATE
	u32 key = 0;
	u64 *progress = lookup(&loop_state, &key);
	if (!progress)
		return 0;
	retry(progress);
#else
	retry();
#endif
	return (u32)decay_load(first, periods) +
		47742 - (u32)decay_load(47742, periods) - 1024 + last;
}

char step_license[] SEC("license") = "GPL";

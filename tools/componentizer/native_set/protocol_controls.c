// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Load-only callers of the declared original native bodies. Never execute.
#ifdef NATIVE_KERNEL_TYPES
#include NATIVE_KERNEL_TYPES
#define CONTROL_FREE_PAGES 0
#else
typedef unsigned long u64;
typedef unsigned int u32;
enum zone_stat_item { CONTROL_FREE_PAGES = 0 };
enum tk_offsets { TK_OFFS_REAL, TK_OFFS_BOOT, TK_OFFS_TAI, TK_OFFS_MAX };
struct timespec64 { long long tv_sec; long tv_nsec; };
#endif
struct zone;
struct pglist_data;
struct printk_ringbuffer;
struct printk_record;
struct cpumask;
struct bpf_cpumask;
extern struct bpf_cpumask *bpf_cpumask_create(void) __attribute__((section(".ksyms")));
extern void bpf_cpumask_release(struct bpf_cpumask *) __attribute__((section(".ksyms")));
extern long long ktime_get_with_offset(enum tk_offsets);
extern long long ktime_get(void);
extern void ktime_get_ts64(struct timespec64 *);
extern void ktime_get_real_ts64(struct timespec64 *);
static const struct timespec64 readonly_time = {};
extern unsigned long native_read_cr4(void);
extern void native_write_cr4(unsigned long);
extern void native_irq_disable(void);
extern unsigned long _copy_from_user(void *, const void *, unsigned long);
extern unsigned long _copy_to_user(void *, const void *, unsigned long);
static const unsigned char readonly_copy_source[16] = {1, 2, 3};
extern long copy_from_kernel_nofault(void *, const void *, unsigned long);
extern long strncpy_from_user(char *, const char *, long);
extern long strnlen_user(const char *, long);
extern int check_zeroed_user(const void *, unsigned long);
extern void __mod_zone_page_state(struct zone *, enum zone_stat_item, long);
extern _Bool _prb_read_valid(struct printk_ringbuffer *, u64 *,
			    struct printk_record *, unsigned int *);
extern u32 __ebpfos_bound_apic_call_read(u32);
extern void __ebpfos_bound_apic_call_write(u32, u32);
extern void __ebpfos_bound_apic_call_eoi(void);
extern void __ebpfos_bound_apic_call_native_eoi(void);
extern u64 __ebpfos_bound_apic_call_icr_read(void);
extern void __ebpfos_bound_apic_call_icr_write(u32, u32);
extern void __ebpfos_bound_apic_call_wait_icr_idle(void);
extern void __ebpfos_bound_apic_call_send_IPI_self(int);
extern void __ebpfos_bound_apic_call_send_IPI_all(int);
extern void __ebpfos_bound_apic_call_send_IPI_allbutself(int);
extern void __ebpfos_bound_apic_call_send_IPI_mask(const struct cpumask *, int);
extern void __ebpfos_bound_apic_call_send_IPI_mask_allbutself(const struct cpumask *, int);
extern void __ebpfos_bound_apic_call_send_IPI(int, int);
extern struct pglist_data contig_page_data __attribute__((section(".ksyms")));
extern struct printk_ringbuffer printk_rb_static __attribute__((section(".ksyms")));

#if CONTROL_CASE >= 77 && CONTROL_CASE <= 86
static const unsigned char scalar_table[256] = {7, 11};
__attribute__((noinline)) u64 bounded_scalar(
	u64 index __attribute__((btf_decl_tag("arg:max:255"))))
{
	return scalar_table[index];
}
#elif CONTROL_CASE == 87
__attribute__((noinline)) u64 bad_pointer_max(
	u64 *pointer __attribute__((btf_decl_tag("arg:max:255"))))
{
	return *pointer;
}
#elif CONTROL_CASE == 88 || CONTROL_CASE == 89 || CONTROL_CASE == 90
static volatile u64 scalar_observation;
#if CONTROL_CASE == 88
#define BAD_SCALAR_TAG __attribute__((btf_decl_tag("arg:max:-1")))
#elif CONTROL_CASE == 89
#define BAD_SCALAR_TAG __attribute__((btf_decl_tag("arg:max:4294967296")))
#else
#define BAD_SCALAR_TAG __attribute__((btf_decl_tag("arg:max:255"), btf_decl_tag("arg:max:254")))
#endif
__attribute__((noinline)) u64 bad_scalar_max(u64 index BAD_SCALAR_TAG)
{
	return index + scalar_observation;
}
#elif CONTROL_CASE == 91
struct scalar_callback_context { u64 value; };
int bounded_callback(unsigned int index __attribute__((btf_decl_tag("arg:max:255"))),
		     struct scalar_callback_context *context)
{
	(void)context;
	return index == 255;
}
static long (*scalar_bpf_loop)(unsigned int, void *, void *, u64) = (void *)181;
#elif CONTROL_CASE == 92
__attribute__((noinline)) u64 bounded_exception(
	u64 cookie __attribute__((btf_decl_tag("arg:max:255"))))
{
	return cookie;
}
#endif

#if CONTROL_CASE == 92
__attribute__((btf_decl_tag("exception_callback:bounded_exception")))
#endif
__attribute__((section("syscall"))) int native_control(void *ctx)
{
	unsigned char destination[16] = {};
	unsigned char source[16] = {};
	u64 seq = 0;
	(void)ctx;
#if CONTROL_CASE == 1
	_copy_from_user(destination, (const void *)0x1234UL, 16);
#elif CONTROL_CASE == 2
	_copy_from_user((void *)0, (const void *)0, 0);
#elif CONTROL_CASE == 3
	_copy_from_user(destination, (const void *)0x1234UL, 17);
#elif CONTROL_CASE == 4
	_copy_from_user((void *)0, (const void *)0x1234UL, 1);
#elif CONTROL_CASE == 5
	_copy_from_user(destination, source, 16);
#elif CONTROL_CASE == 6
	copy_from_kernel_nofault(destination, source, 16);
#elif CONTROL_CASE == 7
	copy_from_kernel_nofault((void *)0, (const void *)0, 0);
#elif CONTROL_CASE == 8
	copy_from_kernel_nofault(destination, source, 17);
#elif CONTROL_CASE == 9
	copy_from_kernel_nofault((void *)0, source, 1);
#elif CONTROL_CASE == 10
	__ebpfos_bound_apic_call_read(0x30);
#elif CONTROL_CASE == 11
	__ebpfos_bound_apic_call_write(0x30, 0);
#elif CONTROL_CASE == 12
	__ebpfos_bound_apic_call_read(4096);
#elif CONTROL_CASE == 13
	__ebpfos_bound_apic_call_write(0x31, 0);
#elif CONTROL_CASE == 14
	__mod_zone_page_state((struct zone *)0, CONTROL_FREE_PAGES, 0);
#elif CONTROL_CASE == 15
	// Optional producer diagnostic, excluded from the verdict matrix:
	// this native symbol is absent from the tested kernel BTF, so libbpf
	// resolution stopped before verification. No trust verdict was observed.
	__mod_zone_page_state((struct zone *)&contig_page_data, CONTROL_FREE_PAGES, 0);
#elif CONTROL_CASE == 16
	_prb_read_valid((struct printk_ringbuffer *)0, &seq, (void *)0, (void *)0);
#elif CONTROL_CASE == 17
	// Optional diagnostic: the tested kernel BTF omits this native symbol.
	// It does not establish a trusted producer or a verifier rejection.
	_prb_read_valid(&printk_rb_static, &seq, (void *)0, (void *)0);
#elif CONTROL_CASE == 18
	strncpy_from_user((char *)destination, (const char *)0x1234UL, 16);
#elif CONTROL_CASE == 19
	strncpy_from_user((char *)destination, (const char *)0x1234UL, 17);
#elif CONTROL_CASE == 20
	strncpy_from_user((char *)destination, (const char *)0x1234UL, -1);
#elif CONTROL_CASE == 21
	strncpy_from_user((char *)destination, (const char *)source, 16);
#elif CONTROL_CASE == 22
	strnlen_user((const char *)0x1234UL, 16);
#elif CONTROL_CASE == 23
	strnlen_user((const char *)source, 16);
#elif CONTROL_CASE == 24
	check_zeroed_user((const void *)0x1234UL, 16);
#elif CONTROL_CASE == 25
	check_zeroed_user(source, 16);
#elif CONTROL_CASE == 26
	strncpy_from_user((char *)destination, (const char *)0x1234UL, *(long *)ctx);
#elif CONTROL_CASE == 27
	long count = *(long *)ctx;
	if (count < 0 || count > 16)
		return 0;
	strncpy_from_user((char *)destination, (const char *)0x1234UL, count);
#elif CONTROL_CASE == 28
	ktime_get_with_offset(TK_OFFS_REAL);
#elif CONTROL_CASE == 29
	ktime_get_with_offset(TK_OFFS_BOOT);
#elif CONTROL_CASE == 30
	ktime_get_with_offset(TK_OFFS_TAI);
#elif CONTROL_CASE == 31
	ktime_get_with_offset((enum tk_offsets)-1);
#elif CONTROL_CASE == 32
	ktime_get_with_offset(TK_OFFS_MAX);
#elif CONTROL_CASE == 33
	ktime_get_with_offset(*(enum tk_offsets *)ctx);
#elif CONTROL_CASE == 34
	int offset = *(int *)ctx;
	if (offset < 0 || offset >= TK_OFFS_MAX)
		return 0;
	ktime_get_with_offset((enum tk_offsets)offset);
#elif CONTROL_CASE == 35
	native_read_cr4();
#elif CONTROL_CASE == 36
	native_write_cr4(native_read_cr4());
#elif CONTROL_CASE == 37
	native_irq_disable();
#elif CONTROL_CASE == 38
	return (int)ktime_get();
#elif CONTROL_CASE == 39
	ktime_get_ts64((struct timespec64 *)destination);
#elif CONTROL_CASE == 40
	ktime_get_ts64((struct timespec64 *)(destination + 8));
#elif CONTROL_CASE == 41
	ktime_get_ts64((struct timespec64 *)0);
#elif CONTROL_CASE == 42
	ktime_get_ts64((struct timespec64 *)&readonly_time);
#elif CONTROL_CASE == 43
	ktime_get_real_ts64((struct timespec64 *)destination);
#elif CONTROL_CASE == 44
	ktime_get_real_ts64((struct timespec64 *)(destination + 8));
#elif CONTROL_CASE == 45
	ktime_get_real_ts64((struct timespec64 *)0);
#elif CONTROL_CASE == 46
	ktime_get_real_ts64((struct timespec64 *)&readonly_time);
#elif CONTROL_CASE == 47
	__ebpfos_bound_apic_call_eoi();
#elif CONTROL_CASE == 48
	__ebpfos_bound_apic_call_native_eoi();
#elif CONTROL_CASE == 49
	return (int)__ebpfos_bound_apic_call_icr_read();
#elif CONTROL_CASE == 50
	__ebpfos_bound_apic_call_icr_write(0, 0);
#elif CONTROL_CASE == 51
	__ebpfos_bound_apic_call_wait_icr_idle();
#elif CONTROL_CASE == 52
	__ebpfos_bound_apic_call_send_IPI_self(246);
#elif CONTROL_CASE == 53
	__ebpfos_bound_apic_call_send_IPI_self(256);
#elif CONTROL_CASE == 54
	__ebpfos_bound_apic_call_send_IPI_all(246);
#elif CONTROL_CASE == 55
	__ebpfos_bound_apic_call_send_IPI_all(256);
#elif CONTROL_CASE == 56
	__ebpfos_bound_apic_call_send_IPI_allbutself(246);
#elif CONTROL_CASE == 57
	__ebpfos_bound_apic_call_send_IPI_allbutself(256);
#elif CONTROL_CASE == 58
	__ebpfos_bound_apic_call_send_IPI_self(-1);
#elif CONTROL_CASE == 59
	__ebpfos_bound_apic_call_send_IPI_self(*(int *)ctx);
#elif CONTROL_CASE == 60
	int vector = *(int *)ctx;
	if (vector < 0 || vector > 255)
		return 0;
	__ebpfos_bound_apic_call_send_IPI_self(vector);
#elif CONTROL_CASE == 61
	__ebpfos_bound_apic_call_send_IPI_mask((struct cpumask *)destination, 252);
#elif CONTROL_CASE == 62
	__ebpfos_bound_apic_call_send_IPI_mask((struct cpumask *)(destination + 12), 252);
#elif CONTROL_CASE == 63
	__ebpfos_bound_apic_call_send_IPI_mask((struct cpumask *)0, 252);
#elif CONTROL_CASE == 64
	__ebpfos_bound_apic_call_send_IPI_mask((struct cpumask *)7UL, 252);
#elif CONTROL_CASE == 65 || CONTROL_CASE == 66 || CONTROL_CASE == 75
	struct bpf_cpumask *mask = bpf_cpumask_create();
	if (!mask)
		return 0;
#if CONTROL_CASE == 66
	bpf_cpumask_release(mask);
#endif
	__ebpfos_bound_apic_call_send_IPI_mask((struct cpumask *)mask, 252);
#if CONTROL_CASE == 65
	bpf_cpumask_release(mask);
#endif
#elif CONTROL_CASE == 67
	__ebpfos_bound_apic_call_send_IPI_mask_allbutself((struct cpumask *)destination, 252);
#elif CONTROL_CASE == 68
	__ebpfos_bound_apic_call_send_IPI_mask_allbutself((struct cpumask *)(destination + 12), 252);
#elif CONTROL_CASE == 69
	__ebpfos_bound_apic_call_send_IPI_mask_allbutself((struct cpumask *)0, 252);
#elif CONTROL_CASE == 70
	__ebpfos_bound_apic_call_send_IPI_mask_allbutself((struct cpumask *)7UL, 252);
#elif CONTROL_CASE == 71 || CONTROL_CASE == 72 || CONTROL_CASE == 76
	struct bpf_cpumask *mask = bpf_cpumask_create();
	if (!mask)
		return 0;
#if CONTROL_CASE == 72
	bpf_cpumask_release(mask);
#endif
	__ebpfos_bound_apic_call_send_IPI_mask_allbutself((struct cpumask *)mask, 252);
#if CONTROL_CASE == 71
	bpf_cpumask_release(mask);
#endif
#elif CONTROL_CASE == 73
	__ebpfos_bound_apic_call_send_IPI_mask((struct cpumask *)destination, 256);
#elif CONTROL_CASE == 74
	__ebpfos_bound_apic_call_send_IPI_mask_allbutself((struct cpumask *)destination, 256);
#elif CONTROL_CASE == 77
	return (int)bounded_scalar(0);
#elif CONTROL_CASE == 78
	return (int)bounded_scalar(255);
#elif CONTROL_CASE == 79
	return (int)bounded_scalar(256);
#elif CONTROL_CASE == 80
	return (int)bounded_scalar((u64)-1);
#elif CONTROL_CASE == 81
	return (int)bounded_scalar(*(u64 *)ctx);
#elif CONTROL_CASE == 82
	u64 index = *(u64 *)ctx;
	if (index > 255)
		return 0;
	return (int)bounded_scalar(index);
#elif CONTROL_CASE == 83
	return (int)bounded_scalar(0x100000001UL);
#elif CONTROL_CASE == 84
	return (int)bounded_scalar((u64)destination);
#elif CONTROL_CASE == 85
	u64 index = *(u64 *)ctx;
	if (index >= 256)
		return 0;
	return (int)bounded_scalar(index + 1);
#elif CONTROL_CASE == 86
	u64 index = *(u64 *)ctx;
	if (index >= 255)
		return 0;
	return (int)bounded_scalar(index + 1);
#elif CONTROL_CASE == 87
	return (int)bad_pointer_max((u64 *)destination);
#elif CONTROL_CASE == 88 || CONTROL_CASE == 89 || CONTROL_CASE == 90
	return (int)bad_scalar_max(0);
#elif CONTROL_CASE == 91
	struct scalar_callback_context context = {};
	return (int)scalar_bpf_loop(2, (void *)bounded_callback, &context, 0);
#elif CONTROL_CASE == 92
	/* The callback is checked from its entry tag even without throwing.
	 * This also works on images whose stock JIT excludes exceptions.
	 */
	return 0;
#elif CONTROL_CASE == 93
	__ebpfos_bound_apic_call_send_IPI(0, 251);
#elif CONTROL_CASE == 94
	__ebpfos_bound_apic_call_send_IPI(__native_count___SCT__apic_call_send_IPI_0 - 1, 251);
#elif CONTROL_CASE == 95
	__ebpfos_bound_apic_call_send_IPI(__native_count___SCT__apic_call_send_IPI_0, 251);
#elif CONTROL_CASE == 96
	__ebpfos_bound_apic_call_send_IPI(-1, 251);
#elif CONTROL_CASE == 97
	__ebpfos_bound_apic_call_send_IPI(0, 256);
#elif CONTROL_CASE == 98
	__ebpfos_bound_apic_call_send_IPI(*(u32 *)ctx, 251);
#elif CONTROL_CASE == 99
	u32 cpu = *(u32 *)ctx;
	if (cpu >= __native_count___SCT__apic_call_send_IPI_0)
		return 0;
	__ebpfos_bound_apic_call_send_IPI(cpu, 251);
#elif CONTROL_CASE == 100
	__ebpfos_bound_apic_call_send_IPI(0, *(u32 *)ctx);
#elif CONTROL_CASE == 101
	__ebpfos_bound_apic_call_send_IPI(0, *(u32 *)ctx & 255);
#elif CONTROL_CASE == 102
	_copy_to_user((void *)0x1234UL, source, sizeof(source));
#elif CONTROL_CASE == 103
	_copy_to_user((void *)0, (const void *)0, 0);
#elif CONTROL_CASE == 104
	_copy_to_user((void *)0x1234UL, source, sizeof(source) + 1);
#elif CONTROL_CASE == 105
	_copy_to_user((void *)0x1234UL, (const void *)0, 1);
#elif CONTROL_CASE == 106
	_copy_to_user(destination, source, sizeof(source));
#elif CONTROL_CASE == 107
	_copy_to_user((void *)0x1234UL, readonly_copy_source, sizeof(readonly_copy_source));
#else
#error unknown CONTROL_CASE
#endif
	return 0;
}
char control_license[] __attribute__((section("license"))) = "GPL";

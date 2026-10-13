// SPDX-License-Identifier: GPL-2.0-only
// Synthetic syscall caller; its admission says nothing about Linux source callers.
#include "user_window_api.h"
#ifdef USER_WINDOW_NATIVE_MSR
#include <asm/msr.h>
#else
extern unsigned long long __rdmsr(unsigned int);
#endif
#ifdef USER_WINDOW_NATIVE_CPUID
#include <asm/cpuid/api.h>
#else
extern void native_cpuid(unsigned int *, unsigned int *, unsigned int *, unsigned int *);
#endif
extern long strncpy_from_user(char *, const char *, long);
extern long strnlen_user(const char *, long);
extern int check_zeroed_user(const void *, unsigned long);
extern int ebpfos_native_get_user_1(const unsigned char *, unsigned char *);
extern int ebpfos_native_get_user_2(const unsigned short *, unsigned short *);
extern int ebpfos_native_get_user_4(const unsigned int *, unsigned int *);
extern int ebpfos_native_get_user_8(const unsigned long long *, unsigned long long *);
extern unsigned long _copy_to_user(void *, const void *, unsigned long);
extern unsigned long _copy_from_user(void *, const void *, unsigned long);
struct user_window_observation user_window_observation;

__attribute__((section("syscall"))) int user_window_entry(struct user_window_request *request)
{
	unsigned long operation = request->operation;
	long count = request->count;
	const char *source = (const char *)request->address;
	user_window_observation.guard_before = USER_WINDOW_GUARD;
	user_window_observation.guard_after = USER_WINDOW_GUARD;
	__builtin_memset(user_window_observation.destination, 0xa5, USER_WINDOW_BYTES);
	if (count > USER_WINDOW_BYTES) {
		user_window_observation.returned = -22;
		return 0;
	}
	if (operation == USER_WINDOW_COPY) {
		if (count < 0) { user_window_observation.returned = -22; return 0; }
		user_window_observation.returned = strncpy_from_user((char *)user_window_observation.destination, source, count);
	} else if (operation == USER_WINDOW_LENGTH)
		user_window_observation.returned = strnlen_user(source, count);
	else if (operation == USER_WINDOW_ZERO)
		user_window_observation.returned = check_zeroed_user(source, count);
	else if (operation == USER_WINDOW_READ_1)
		user_window_observation.returned = ebpfos_native_get_user_1((const unsigned char *)source, (unsigned char *)user_window_observation.destination);
	else if (operation == USER_WINDOW_READ_2)
		user_window_observation.returned = ebpfos_native_get_user_2((const unsigned short *)source, (unsigned short *)user_window_observation.destination);
	else if (operation == USER_WINDOW_READ_4)
		user_window_observation.returned = ebpfos_native_get_user_4((const unsigned int *)source, (unsigned int *)user_window_observation.destination);
	else if (operation == USER_WINDOW_READ_8)
		user_window_observation.returned = ebpfos_native_get_user_8((const unsigned long long *)source, (unsigned long long *)user_window_observation.destination);
	else if (operation == USER_WINDOW_BLOCK_TO) {
		if (count < 0) { user_window_observation.returned = -22; return 0; }
#pragma clang loop unroll(full)
		for (unsigned byte = 0; byte < USER_WINDOW_BYTES; byte++)
			user_window_observation.destination[byte] = (unsigned char)(count + byte * 17);
		user_window_observation.returned = _copy_to_user((void *)source, user_window_observation.destination, count);
	} else if (operation == USER_WINDOW_BLOCK_FROM) {
		if (count < 0) { user_window_observation.returned = -22; return 0; }
		user_window_observation.returned = _copy_from_user(user_window_observation.destination, source, count);
	} else if (operation == USER_WINDOW_MSR) {
		unsigned int index = (unsigned int)request->address;
#ifdef USER_WINDOW_MSR_FAULT_WRITES
		/* Exercise constant specialization and original exception recovery. */
		__wrmsrq(0xdeadbeefU, 0);
		__wrmsrq(0xdeadbeefU, 0x1234567887654321ULL);
		__wrmsrq(0xdeadbeefU, ~0ULL);
		(void)__rdmsr(0xdeadbeefU);
#endif
		unsigned long long value = __rdmsr(index);
		/* Kernel entry addresses vary across the two native images. */
		user_window_observation.returned = (long)(index == 0xc0000082U ? value >> 32 : value);
	}
	else if (operation == USER_WINDOW_CPUID) {
		unsigned int eax = (unsigned int)request->address, ebx = 0;
		unsigned int ecx = (unsigned int)count, edx = 0;
		native_cpuid(&eax, &ebx, &ecx, &edx);
		((unsigned int *)user_window_observation.destination)[0] = eax;
		((unsigned int *)user_window_observation.destination)[1] = ebx;
		((unsigned int *)user_window_observation.destination)[2] = ecx;
		((unsigned int *)user_window_observation.destination)[3] = edx;
		user_window_observation.returned = 0;
	}
	else
		user_window_observation.returned = -22;
	return 0;
}
char user_window_license[] __attribute__((section("license"))) = "GPL";

// SPDX-License-Identifier: GPL-2.0-only
// Synthetic syscall caller; its admission says nothing about Linux source callers.
#include "user_window_api.h"
extern long strncpy_from_user(char *, const char *, long);
extern long strnlen_user(const char *, long);
extern int check_zeroed_user(const void *, unsigned long);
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
	else
		user_window_observation.returned = -22;
	return 0;
}
char user_window_license[] __attribute__((section("license"))) = "GPL";

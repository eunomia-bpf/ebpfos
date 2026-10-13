/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef SC_USER_WINDOW_API_H
#define SC_USER_WINDOW_API_H
#define USER_WINDOW_IOCTL 0xc0f1
#define USER_WINDOW_COPY 1
#define USER_WINDOW_LENGTH 2
#define USER_WINDOW_ZERO 3
#define USER_WINDOW_READ_1 4
#define USER_WINDOW_READ_2 5
#define USER_WINDOW_READ_4 6
#define USER_WINDOW_READ_8 7
#define USER_WINDOW_BLOCK_TO 8
#define USER_WINDOW_BLOCK_FROM 9
#define USER_WINDOW_MSR 10
#define USER_WINDOW_CPUID 11
#define USER_WINDOW_BYTES 64
#define USER_WINDOW_GUARD 0x0123456789abcdefULL
struct user_window_request {
	unsigned long operation;
	unsigned long address;
	long count;
};
struct user_window_observation {
	unsigned long guard_before;
	long returned;
	unsigned char destination[USER_WINDOW_BYTES];
	unsigned long guard_after;
};
struct user_window_ioctl {
	struct user_window_request request;
	struct user_window_observation observation;
};
#endif

/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <linux/types.h>
#define PP_SELECT 0x505001
#define PP_MEASURE 0x505002
struct pp_select { __s32 program; __u32 native_function, compiled_function, version; };
struct pp_measure { __u64 cycles, calls, tsc_khz; __s64 sum; };

#define PP_VIEW_CREATE 0x505003
#define PP_PROCESS_VIEW_FD 127
struct pp_view_create {
 struct pp_select source;
 __s32 descriptor;
 __u32 reserved;
};

#define PP_VIEW_BATCH_CREATE 0x505004
struct pp_view_batch {
 struct pp_select sources[2];
 __s32 descriptor;
 __u32 reserved;
};

#define PP_OBJECT_CREATE 0x505005
struct pp_object_create { __s32 descriptor; __u32 reserved; };

#define PP_FILE_BIND 0x505006
struct pp_file_bind { __u64 address, length; };
#define PP_FILE_MEASURE 0x505007
struct pp_file_measure { struct pp_measure result; __u64 address; };
/* Rebind this mm's diagnostic file VMAs to the selected immutable view.
 * Return the changed VMA count directly; no fallible response copy follows
 * publication. Existing file data/layout and fault callbacks stay intact. */
#define PP_FILE_REBIND 0x505008
/* Diagnostic regular-file constructor. Reopen the same inode with the source
 * descriptor's access flags and capture the selected view once. Return a new
 * cloexec descriptor directly. mmap then installs that object's operations. */
#define PP_FILE_CREATE 0x505009
struct pp_file_create { __s32 source; __u32 reserved; };
#define PP_COMPONENT_VIEW_CREATE 0x50500a
#define PP_FILE_REMAP_MEASURE 0x50500b

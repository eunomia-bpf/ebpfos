/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FILEREF_COMPONENT_H
#define RT_FILEREF_COMPONENT_H
#ifdef __cplusplus
// Keep Linux C typedefs separate from libc and preserve the C bool spelling.
namespace rt_fileref_source {
typedef bool rt_fileref_bool;
#pragma push_macro("bool")
#pragma push_macro("private")
#undef private
#define private rt_fileref_private
#pragma push_macro("_Bool")
#undef bool
#undef _Bool
#define bool rt_fileref_bool
#define _Bool rt_fileref_bool
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wignored-attributes"
#include "fileref_types.h"
#pragma clang diagnostic pop
#pragma pop_macro("_Bool")
#pragma pop_macro("bool")
#pragma pop_macro("private")
}
using rt_fileref_source::file;
using rt_fileref_source::file_ref_t;
using rt_fileref_source::cred;
using rt_fileref_source::file_ra_state;
using rt_fileref_source::mutex;
using rt_fileref_source::path;
using rt_fileref_source::callback_head;
#else
#include "fileref_types.h"
#endif
struct rt_fileref_view {
 unsigned long calls,batches,flags,mode,cred0,cred1,selected,before_count,after_count,first,last,initialized_count;
};
struct rt_fileref_storage {
 struct file file;
 struct cred creds[2];
 struct cred *anchor;
 struct rt_fileref_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_fileref_request {
 unsigned long long base,probe;
 long long feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_fileref_view result;
};
struct rt_fileref_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_fileref_storage rt_fileref_owned;
extern volatile struct rt_fileref_hold rt_fileref_hold;
int rt_fileref_entry(struct rt_fileref_request *);
#endif

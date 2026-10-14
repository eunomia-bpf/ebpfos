/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_VMA_COMPONENT_H
#define RT_VMA_COMPONENT_H
#ifdef __cplusplus
// Keep Linux C typedefs separate from libc and preserve the C bool spelling.
namespace rt_vma_source {
typedef bool rt_vma_bool;
#pragma push_macro("bool")
#pragma push_macro("_Bool")
#undef bool
#undef _Bool
#define bool rt_vma_bool
#define _Bool rt_vma_bool
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wignored-attributes"
#include "vma_types.h"
#pragma clang diagnostic pop
#pragma pop_macro("_Bool")
#pragma pop_macro("bool")
}
using rt_vma_source::vma_merge_struct;
using rt_vma_source::vm_area_struct;
using rt_vma_source::mm_struct;
using rt_vma_source::anon_vma;
using rt_vma_source::anon_vma_chain;
using rt_vma_source::list_head;
#else
#include "vma_types.h"
#endif
#ifdef __cplusplus
#define RT_VMA_ASSERT static_assert
#define RT_VMA_FACT(name) rt_vma_source::name
#else
#define RT_VMA_ASSERT _Static_assert
#define RT_VMA_FACT(name) name
#endif
RT_VMA_ASSERT(sizeof(struct mm_struct)==RT_VMA_FACT(SOURCE_SIZE_mm_struct),"mm layout");
RT_VMA_ASSERT(sizeof(struct vma_merge_struct)==RT_VMA_FACT(SOURCE_SIZE_vma_merge_struct),"merge layout");
RT_VMA_ASSERT(sizeof(struct vm_area_struct)==RT_VMA_FACT(SOURCE_SIZE_vm_area_struct),"area layout");
RT_VMA_ASSERT(__builtin_offsetof(struct mm_struct,total_vm)==RT_VMA_FACT(SOURCE_OFFSET_mm_struct_total_vm),"counter offset");
RT_VMA_ASSERT(__builtin_offsetof(struct vm_area_struct,anon_vma)==RT_VMA_FACT(SOURCE_OFFSET_vm_area_struct_anon_vma),"anonymous memory offset");
#undef RT_VMA_ASSERT
#undef RT_VMA_FACT
struct rt_vma_view {
 unsigned long calls,batches,total_vm,data_vm,exec_vm,stack_vm;
 unsigned left,right,anon_left,anon_right,pattern,account_flags;
};
struct rt_vma_storage {
 struct mm_struct mm;
 struct vma_merge_struct merge;
 struct vm_area_struct vmas[4] __attribute__((aligned(64)));
 struct anon_vma anon[2];
 struct anon_vma_chain chains[4][2];
 struct rt_vma_view view;
 unsigned long marker;
} __attribute__((aligned(64)));
struct rt_vma_request {
 unsigned long long base,probe;
 long long feed;
 unsigned reset,pattern,hold,before,after;
 struct rt_vma_view result;
};
struct rt_vma_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_vma_storage rt_vma_owned;
extern volatile struct rt_vma_hold rt_vma_hold;
int rt_vma_entry(struct rt_vma_request *);
#endif

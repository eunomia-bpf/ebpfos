/* SPDX-License-Identifier: GPL-2.0-only */
/* Test observer: compare the C producer layout with the C++ KVM reader. */
#include <stdio.h>
#include "vma_component.h"
int main(void) {
 puts("type,field,offset,size");
#define RT_LAYOUT(type,field) printf(#type "," #field ",%zu,%zu\n",__builtin_offsetof(struct type,field),sizeof(((struct type *)0)->field))
#define RT_SIZE(type) printf(#type ",*,0,%zu\n",sizeof(struct type))
 RT_SIZE(rt_vma_storage);RT_SIZE(rt_vma_view);RT_SIZE(mm_struct);RT_SIZE(vma_merge_struct);RT_SIZE(vm_area_struct);RT_SIZE(anon_vma);RT_SIZE(anon_vma_chain);RT_SIZE(list_head);
 RT_LAYOUT(rt_vma_storage,mm);RT_LAYOUT(rt_vma_storage,merge);RT_LAYOUT(rt_vma_storage,vmas);RT_LAYOUT(rt_vma_storage,anon);RT_LAYOUT(rt_vma_storage,chains);RT_LAYOUT(rt_vma_storage,view);RT_LAYOUT(rt_vma_storage,marker);
 RT_LAYOUT(mm_struct,total_vm);RT_LAYOUT(mm_struct,data_vm);RT_LAYOUT(mm_struct,exec_vm);RT_LAYOUT(mm_struct,stack_vm);
 RT_LAYOUT(vma_merge_struct,mm);RT_LAYOUT(vma_merge_struct,prev);RT_LAYOUT(vma_merge_struct,next);RT_LAYOUT(vma_merge_struct,middle);RT_LAYOUT(vma_merge_struct,copied_from);RT_LAYOUT(vma_merge_struct,start);RT_LAYOUT(vma_merge_struct,end);RT_LAYOUT(vma_merge_struct,pgoff);RT_LAYOUT(vma_merge_struct,vm_flags);RT_LAYOUT(vma_merge_struct,anon_vma);
 RT_LAYOUT(vm_area_struct,vm_start);RT_LAYOUT(vm_area_struct,vm_end);RT_LAYOUT(vm_area_struct,vm_mm);RT_LAYOUT(vm_area_struct,vm_flags);RT_LAYOUT(vm_area_struct,anon_vma_chain);RT_LAYOUT(vm_area_struct,anon_vma);RT_LAYOUT(vm_area_struct,vm_pgoff);
 RT_LAYOUT(anon_vma_chain,vma);RT_LAYOUT(anon_vma_chain,anon_vma);RT_LAYOUT(anon_vma_chain,same_vma);RT_LAYOUT(list_head,next);RT_LAYOUT(list_head,prev);
 return 0;
}

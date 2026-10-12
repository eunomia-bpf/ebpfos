/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/mm_types.h>
#include "vm_fixture.h"
struct rt_vm_storage { struct mm_struct objects[RT_VM_SLOTS]; };
extern struct rt_vm_storage rt_vm_storage;
extern void RT_VM_SOURCE(struct mm_struct *,vm_flags_t,long);
static void observe(unsigned int slot)
{
 struct mm_struct *mm=&rt_vm_storage.objects[slot];
 struct rt_vm_observation *out=&rt_vm_data.observations[slot];
 out->total=mm->total_vm;out->exec=mm->exec_vm;out->stack=mm->stack_vm;out->data=mm->data_vm;
 ++out->calls;
}
int RT_VM_SEGMENT(const struct rt_vm_request *request)
{
 unsigned int slot=request->slot;if(slot>=RT_VM_SLOTS)return -22;
 struct mm_struct *mm=&rt_vm_storage.objects[slot];
 rt_vm_data.observations[slot].first=RT_VM_VERSION;
 RT_VM_SOURCE(mm,request->flags,request->pages);observe(slot);
 if(request->hold){int error=rt_vm_hold(slot);if(error)return error;}
 rt_vm_data.observations[slot].second=RT_VM_VERSION;
 RT_VM_SOURCE(mm,request->flags,-request->pages);observe(slot);
 return 0;
}

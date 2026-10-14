/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdio.h>
#include <stddef.h>
#include "protection_component.h"
int main(void){puts("type,field,offset,size");
#define S(t) printf(#t ",*,0,%zu\n",sizeof(struct t))
#define F(t,f) printf(#t "," #f ",%zu,%zu\n",offsetof(struct t,f),sizeof(((struct t *)0)->f))
S(rt_protection_storage);S(rt_protection_view);S(vm_area_struct);S(vm_operations_struct);S(file);S(address_space);S(inode);S(super_block);S(backing_dev_info);
F(rt_protection_storage,vma);F(rt_protection_storage,ops);F(rt_protection_storage,file);F(rt_protection_storage,mapping);F(rt_protection_storage,inode);F(rt_protection_storage,super);F(rt_protection_storage,bdi);F(rt_protection_storage,view);F(rt_protection_storage,marker);F(vm_area_struct,vm_page_prot);F(vm_area_struct,vm_flags);F(vm_area_struct,vm_ops);F(vm_area_struct,vm_file);F(file,f_mapping);F(address_space,host);F(inode,i_sb);F(super_block,s_bdi);F(backing_dev_info,capabilities);
return 0;}

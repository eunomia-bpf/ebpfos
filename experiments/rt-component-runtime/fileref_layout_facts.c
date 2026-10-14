/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdio.h>
#include <stddef.h>
#include "fileref_component.h"
#ifdef RT_FILEREF_LAYOUT
#include "fileref_layout_types.h"
#endif
int main(void){puts("type,field,offset,size");
#define S(t) printf(#t ",*,0,%zu\n",sizeof(struct t))
#define F(t,f) printf(#t "," #f ",%zu,%zu\n",offsetof(struct t,f),sizeof(((struct t *)0)->f))
S(rt_fileref_storage);S(rt_fileref_view);S(file);S(cred);S(file_ra_state);S(mutex);S(path);S(callback_head);
F(rt_fileref_storage,file);F(rt_fileref_storage,creds);F(rt_fileref_storage,anchor);F(rt_fileref_storage,view);F(rt_fileref_storage,marker);F(file,f_flags);F(file,f_mode);F(file,f_cred);F(file,f_ref);F(file,f_pos_lock);F(file,f_ra);F(cred,usage);F(cred,non_rcu);
#ifdef RT_FILEREF_LAYOUT
S(rt_fileref_live);S(rt_fileref_record);S(rt_fileref_record_v2);
F(rt_fileref_live,reference);F(rt_fileref_live,target);F(rt_fileref_live,const_target);F(rt_fileref_live,opaque_target);F(rt_fileref_live,anchor);F(rt_fileref_live,view);F(rt_fileref_live,marker);F(rt_fileref_record,state);F(rt_fileref_record_v2,reserved);F(rt_fileref_record_v2,state);
#endif
return 0;}

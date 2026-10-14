#include <stdio.h>
#include <stddef.h>
#include "loadavg_component.h"
int main(void){puts("type,field,offset,size");
#define S(t) printf(#t ",*,0,%zu\n",sizeof(struct t))
#define F(t,f) printf(#t "," #f ",%zu,%zu\n",offsetof(struct t,f),sizeof(((struct t *)0)->f))
S(rt_loadavg_storage);S(rt_loadavg_view);S(rq);F(rt_loadavg_storage,rq);F(rt_loadavg_storage,view);F(rt_loadavg_storage,marker);F(rq,nr_running);F(rq,nr_uninterruptible);F(rq,calc_load_update);F(rq,calc_load_active);
return 0;}

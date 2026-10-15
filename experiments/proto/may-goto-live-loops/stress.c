// SPDX-License-Identifier: GPL-2.0-only
// Long valid inputs distinguish the stock timed escape from a source result.
#include <linux/module.h>
#include <linux/vmalloc.h>
#include <linux/string.h>
static unsigned long length_address,compare_address,unbounded_address;
module_param(length_address,ulong,0400);module_param(compare_address,ulong,0400);module_param(unbounded_address,ulong,0400);
static int __init start(void){char *a,*b;size_t n=8*1024*1024,result;int compared;if(!length_address||!compare_address||!unbounded_address)return -EINVAL;a=vmalloc(n+1);b=vmalloc(n+1);if(!a||!b){vfree(a);vfree(b);return -ENOMEM;}memset(a,'a',n);memset(b,'a',n);a[n]=b[n]=0;
 result=((size_t (*)(const char*,size_t))length_address)(a,n);pr_info("MAY_STRESS,strnlen,%zu,%zu\n",n,result);compared=((int (*)(const char*,const char*))compare_address)(a,b);pr_info("MAY_STRESS,strcmp,%zu,%d\n",n,compared);result=((size_t (*)(const char*))unbounded_address)(a);pr_info("MAY_STRESS,strlen,%zu,%zu\n",n,result);vfree(a);vfree(b);return 0;}
static void __exit stop(void){}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");

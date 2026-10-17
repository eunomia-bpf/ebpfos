// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/ktime.h>
#include <asm/asm.h>
#include <asm/extable.h>
struct answer{u64 value;u32 status;};
#define LOAD(width,suffix,part) \
static noinline struct answer load##width(const void *source,u64 initial) { \
 u64 value=initial;u32 fault=1; \
 asm volatile("1: mov" suffix " %2,%" part "0\nmovl $0,%1\n2:\n" \
 _ASM_EXTABLE_TYPE(1b,2b,EX_TYPE_UACCESS) \
 : "+r"(value),"+r"(fault):"m"(*(const u##width*)source):"memory"); \
 return (struct answer){value,fault}; }
LOAD(8,"b","b") LOAD(16,"w","w") LOAD(32,"l","k") LOAD(64,"q","q")
static noinline u64 zeropad(const void *source){u64 value;
 asm volatile("1: movq %1,%0\n2:\n" _ASM_EXTABLE_TYPE(1b,2b,EX_TYPE_ZEROPAD):"=r"(value):"m"(*(const u64*)source):"memory");return value;}
static volatile u64 sink;
static int __init start(void){
 unsigned char *page=vmalloc(PAGE_SIZE);unsigned i,j,bad=0,cases=0;
 struct answer (*loads[])(const void*,u64)={load8,load16,load32,load64};
 if(!page)return -ENOMEM;
 for(i=0;i<PAGE_SIZE;++i)page[i]=i;
 // vmalloc reserves a guard page; ensure these are actual unmapped addresses.
 if(vmalloc_to_page(page+PAGE_SIZE)){vfree(page);return -EINVAL;}
 pr_info("PX3_MAPPING mapped=%d guard_unmapped=%d page_size=%lu\n",vmalloc_to_page(page)!=NULL,vmalloc_to_page(page+PAGE_SIZE)==NULL,PAGE_SIZE);
 for(i=0;i<4;++i)for(j=0;j<12;++j){
  unsigned width=1u<<i,offset=PAGE_SIZE-8+j;u64 expected=0;struct answer a;
  bool fault=offset+width>PAGE_SIZE;
  if(!fault)for(unsigned k=0;k<width;++k)expected|=(u64)page[offset+k]<<(8*k);
  a=loads[i](page+offset,0);++cases;if(a.status!=fault||a.value!=expected)++bad;
  pr_info("PX3_LOAD width=%u offset=%u value=%llx status=%u expected=%llx fault=%d\n",width*8,offset,a.value,a.status,expected,fault);
 }
 {struct answer a=load64(page+PAGE_SIZE,0x1122334455667788ULL);++cases;
  if(a.status!=1||a.value!=0x1122334455667788ULL)++bad;
  pr_info("PX3_RETAIN value=%llx status=%u\n",a.value,a.status);}
 for(i=1;i<8;++i){u64 expected=0,out;for(j=0;j<i;++j)expected|=(u64)page[PAGE_SIZE-i+j]<<(8*j);
  out=zeropad(page+PAGE_SIZE-i);++cases;if(out!=expected)++bad;
  pr_info("PX3_ZEROPAD readable=%u value=%llx expected=%llx\n",i,out,expected);}
 for(i=0;i<2;++i){u64 start=ktime_get_ns(),sum=0,elapsed;unsigned n=10000;
  for(j=0;j<n;++j){struct answer a=load64(page+(i?PAGE_SIZE:0),0);sum+=a.value+a.status;}
  elapsed=ktime_get_ns()-start;sink=sum;
  pr_info("PX3_LOAD_COST fault=%u calls=%u ns=%llu checksum=%llu\n",i,n,elapsed,sum);}
 pr_info("PX3_FAULT_DONE cases=%u mismatches=%u\n",cases,bad);vfree(page);return bad?-EINVAL:0;
}
static void __exit stop(void){}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Native exception-table MOV prototype");

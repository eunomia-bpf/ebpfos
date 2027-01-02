/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Read the actual hardware root. No mapping is installed or split. */
#include <linux/mm.h>
#include <linux/slab.h>
#include <asm/pgtable.h>
#include <asm/tlbflush.h>
static void l6_plt_walk(struct l6_plt_range *r)
{
 pgd_t *root=(pgd_t *)__va(read_cr3_pa());
 unsigned long address=r->start;
 r->pages4k=r->pages2m=r->pages1g=r->first_pfn=0;
 while(address<r->end) {
  pgd_t *pgd=pgd_offset_pgd(root,address);
  p4d_t *p4d; pud_t *pud; pmd_t *pmd; pte_t *pte;
  unsigned long next=(address | (PAGE_SIZE-1))+1;
  if(pgd_none(*pgd)||pgd_bad(*pgd)){next=(address | (PGDIR_SIZE-1))+1;goto advance;}
  p4d=p4d_offset(pgd,address);
  if(p4d_none(*p4d)||p4d_bad(*p4d)){next=(address | (P4D_SIZE-1))+1;goto advance;}
  pud=pud_offset(p4d,address);
  if(pud_leaf(*pud)) {
   ++r->pages1g;if(!r->first_pfn)r->first_pfn=pud_pfn(*pud)+(address&(PUD_SIZE-1))/PAGE_SIZE;
   next=(address | (PUD_SIZE-1))+1;goto advance;
  }
  if(pud_none(*pud)||pud_bad(*pud)){next=(address | (PUD_SIZE-1))+1;goto advance;}
  pmd=pmd_offset(pud,address);
  if(pmd_leaf(*pmd)) {
   ++r->pages2m;if(!r->first_pfn)r->first_pfn=pmd_pfn(*pmd)+(address&(PMD_SIZE-1))/PAGE_SIZE;
   next=(address | (PMD_SIZE-1))+1;goto advance;
  }
  if(pmd_none(*pmd)||pmd_bad(*pmd)){next=(address | (PMD_SIZE-1))+1;goto advance;}
  pte=pte_offset_kernel(pmd,address);
  if(pte_present(*pte)){++r->pages4k;if(!r->first_pfn)r->first_pfn=pte_pfn(*pte);}
advance:
  if(next<=address)break;
  address=next;
 }
}
static long l6_plt_pages(unsigned long argument)
{
 struct l6_plt_info info;
 if(copy_from_user(&info,(void __user *)argument,sizeof(info)))return -EFAULT;
 info.task_bytes=sizeof(struct task_struct);info.mm_bytes=sizeof(struct mm_struct);
 info.private_task_binding_bytes=0;
#if defined(CONFIG_EBPFOS) && !defined(CONFIG_EBPFOS_PLT)
 if(current->ebpfos_task_rule)
  info.private_task_binding_bytes=ksize(current->ebpfos_task_rule);
#endif
 info.private_root=read_cr3_pa()!=__pa(current->active_mm->pgd);
 info.direct.start=(unsigned long)__va(0);info.direct.end=info.direct.start+(4ULL<<30);
 info.target.start=(unsigned long)l6_plt_target;info.target.end=info.target.start+1;
 l6_plt_walk(&info.text);l6_plt_walk(&info.direct);l6_plt_walk(&info.target);
 return copy_to_user((void __user *)argument,&info,sizeof(info))?-EFAULT:0;
}

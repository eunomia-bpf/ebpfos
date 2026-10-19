/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SQLITE_MEMORY_UNMAP_H
#define RT_SQLITE_MEMORY_UNMAP_H
/* Ordinary syscall paths: rejected requests leave a live alias unchanged;
 * removing a middle page preserves the neighboring file-backed aliases. */
static int memory_unmap_checks(FILE *out,unsigned group,unsigned version,int backing,void *alias)
{
 int errors=0;errno=0;
 int rc=syscall(SYS_munmap,alias,0UL),bad=rc!=-1||errno!=EINVAL;
 fprintf(out,"%u,%u,zero-length-unmap,%d\n",group,version,bad);errors+=bad;
 errno=0;rc=syscall(SYS_munmap,(char*)alias+1,4096UL);bad=rc!=-1||errno!=EINVAL;
 fprintf(out,"%u,%u,unaligned-unmap,%d\n",group,version,bad);errors+=bad;
 unsigned char expected[12288],resident=0;
 void *pages=mmap(NULL,sizeof(expected),PROT_READ,MAP_SHARED,backing,0);
 bad=pages==MAP_FAILED||pread(backing,expected,sizeof(expected),0)!=sizeof(expected);
 if(!bad){
  rc=syscall(SYS_munmap,(char*)pages+4096,4096UL);errno=0;
  bad=rc||mincore((char*)pages+4096,4096,&resident)!=-1||errno!=ENOMEM;
  if(!bad)bad=memcmp(pages,expected,4096)||memcmp((char*)pages+8192,expected+8192,4096);
 }
 if(pages!=MAP_FAILED)bad|=munmap(pages,sizeof(expected))!=0;
 fprintf(out,"%u,%u,middle-unmap-retains-neighbors,%d\n",group,version,bad);errors+=bad;
 return errors;
}
#endif

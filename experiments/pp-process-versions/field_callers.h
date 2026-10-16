/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
/* These are userspace functional and timing callers. Selection precedes mmap;
 * each attached VMA retains its own immutable view until unmap.
 */
static int field_result(unsigned version,int shared,unsigned long address)
{return version==0 || (version==2&&(!shared||(address&65535)))?-22:0;}
static int field_cases(int device,int *views,unsigned group,int input,int output)
{
 for(unsigned step=0;step<3;step++){
  unsigned version=(group+step)%3;
  if(dup2(views[version],PP_PROCESS_VIEW_FD)<0||rendezvous(input,output,'f'))return 1;
  for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
   unsigned char *p=mapping_mode(device,kind,shared);
   if(p==MAP_FAILED)return 2;
   unsigned long address=(unsigned long)p+4096;
   int expected=field_result(version,shared,address);
   for(unsigned window=0;window<128;window++){
    struct pp_file_measure sample={.address=(unsigned long)p};
    if(ioctl(device,PP_FILE_MEASURE,&sample)||sample.result.calls!=1024||sample.result.sum!=1024*expected)return 3;
    printf("field-cost,%u,%u,%u,%u,%u,%u,%lu,%llu,%llu,%lld,%llu\n",group,step,version,shared,kind,window,address,
           (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,
           (long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
   }
   /* A full 64-KiB range has two boundaries of the same alignment. */
   errno=0;int actual=mprotect((void*)address,65536,PROT_READ),error=errno;
   int result=actual==-1&&error==EINVAL?-22:actual==0?0:1;
   if(result!=expected||(!result&&mprotect((void*)address,65536,PROT_READ|PROT_WRITE)))return 4;
   int file=open("/file-store/aligned-policy",O_RDWR);if(file<0)return 5;
   unsigned char *alias=mmap(NULL,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,file,0);close(file);
   if(alias==MAP_FAILED)return 6;
   unsigned long byte=8192+group*8;
   if(p[byte]||alias[byte])return 7;
   p[byte]=0xc0+group;
   if(p[byte]!=0xc0+group||alias[byte]!=(shared?0xc0+group:0))return 8;
   p[byte]=0;
   if(p[byte]||alias[byte]||munmap(alias,PP_ALIGNED_LENGTH)||munmap(p,PP_ALIGNED_LENGTH))return 9;
   printf("field-case,%u,%u,%u,%u,%u,%lu,%d,1,1\n",group,step,version,shared,kind,address,result);
  }
  if(rendezvous(input,output,'g'))return 10;
 }
 return 0;
}

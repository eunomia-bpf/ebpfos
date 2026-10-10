// SPDX-License-Identifier: GPL-2.0
// Native KVM carrier: queue an actual NMI inside #UD taken by an active NMI.
#include <linux/kvm.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include <vector>
#include <initializer_list>
static void checked(bool ok,const char *name) { if(!ok){perror(name);exit(1);} }
static bool guest(int kvm,const std::vector<char>&code,unsigned mode,unsigned trial) {
  int vm=ioctl(kvm,KVM_CREATE_VM,0);checked(vm>=0,"create VM");
  constexpr unsigned size=2<<20;
  auto *mem=static_cast<unsigned char *>(mmap(nullptr,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));checked(mem!=MAP_FAILED,"memory");
  kvm_userspace_memory_region region={};region.memory_size=size;region.userspace_addr=(unsigned long)mem;checked(!ioctl(vm,KVM_SET_USER_MEMORY_REGION,&region),"register memory");
  memcpy(mem+0x10000,code.data(),code.size());
  *reinterpret_cast<unsigned *>(mem+0x60000)=mode;
  *reinterpret_cast<unsigned *>(mem+0x60004)=trial;
  auto table=[&](unsigned at){return reinterpret_cast<unsigned long long *>(mem+at);};
  table(0x1000)[0]=0x2003;table(0x2000)[0]=0x3003;table(0x3000)[0]=0x5003;
  for(unsigned i=0;i<512;i++)table(0x5000)[i]=(i*4096)|3;
  // Flat GDT descriptors are needed when IRETQ reloads CS/SS.
  auto *gdt=reinterpret_cast<unsigned long long *>(mem+0x8000);
  gdt[0]=0;gdt[1]=0x00af9b000000ffffULL;gdt[2]=0x00cf93000000ffffULL;
  gdt[3]=gdt[4]=0;
  gdt[5]=103ULL|(0xb000ULL<<16)|(0x89ULL<<40);gdt[6]=0;
  int cpu=ioctl(vm,KVM_CREATE_VCPU,0);checked(cpu>=0,"create CPU");
  kvm_sregs s={};checked(!ioctl(cpu,KVM_GET_SREGS,&s),"get registers");
  s.gdt.base=0x8000;s.gdt.limit=55;
  s.cr0=0x80000011;s.cr3=0x1000;s.cr4=0x20;s.efer=0x500;
  kvm_segment cs={};cs.limit=~0u;cs.selector=8;cs.type=11;cs.present=1;cs.s=1;cs.l=1;s.cs=cs;
  kvm_segment ds=cs;ds.selector=16;ds.type=3;ds.l=0;ds.db=1;s.ds=s.es=s.ss=ds;s.gs=ds;s.gs.base=0x30000;
  checked(!ioctl(cpu,KVM_SET_SREGS,&s),"set special registers");
  kvm_regs r={};r.rip=0x10000;r.rsp=0x1f0000;r.rflags=2;checked(!ioctl(cpu,KVM_SET_REGS,&r),"set registers");
  int runsize=ioctl(kvm,KVM_GET_VCPU_MMAP_SIZE,0);
  auto *run=static_cast<kvm_run *>(mmap(nullptr,runsize,PROT_READ|PROT_WRITE,MAP_SHARED,cpu,0));checked(run!=MAP_FAILED,"run map");
  fflush(stdout);
  unsigned injections=0,queued=0,tails=0,resumes=0,fault_tails=0;
  for(;;) {
    checked(!ioctl(cpu,KVM_RUN,0),"KVM_RUN");
    if(run->exit_reason==KVM_EXIT_HLT)break;
    if(run->exit_reason==KVM_EXIT_IO&&run->io.port==0xe9&&run->io.direction==KVM_EXIT_IO_OUT) {
      fwrite(reinterpret_cast<char *>(run)+run->io.data_offset,run->io.size,run->io.count,stdout);
    } else if(run->exit_reason==KVM_EXIT_IO&&run->io.port>=0xea&&run->io.port<=0xee&&
              run->io.direction==KVM_EXIT_IO_OUT&&run->io.size==1&&run->io.count==1) {
      bool inject=run->io.port==0xea,queue=run->io.port==0xeb,tail=run->io.port==0xec,fault_tail=run->io.port==0xee;
      kvm_regs at={};kvm_sregs special={};kvm_vcpu_events before={},after={};
      checked(!ioctl(cpu,KVM_GET_REGS,&at),"get registers");
      checked(!ioctl(cpu,KVM_GET_SREGS,&special),"get segments");
      checked(!ioctl(cpu,KVM_GET_VCPU_EVENTS,&before),"get NMI events");
      if(inject||queue)checked(!ioctl(cpu,KVM_NMI,0),"inject NMI");
      checked(!ioctl(cpu,KVM_GET_VCPU_EVENTS,&after),"get post NMI events");
      printf("PX3_EXC_%s mode=%u trial=%u rip=%llu cs=%u rflags=%llu rsp=%llu masked_before=%u pending_before=%u injected_before=%u masked_after=%u pending_after=%u injected_after=%u\n",
             inject?"INJECT":queue?"QUEUED":tail?"NMI_TAIL":fault_tail?"FAULT_TAIL":"RESUME",mode,trial,
             at.rip,special.cs.selector,at.rflags,at.rsp,
             before.nmi.masked,before.nmi.pending,before.nmi.injected,
             after.nmi.masked,after.nmi.pending,after.nmi.injected);
      if(inject)injections++;else if(queue)queued++;else if(tail)tails++;else if(fault_tail)fault_tails++;else resumes++;
    } else {fprintf(stderr,"unexpected KVM exit=%u\n",run->exit_reason);return 1;}
  }
  printf("PX3_EXC_HOST mode=%u trial=%u injections=%u queued=%u tails=%u fault_tails=%u resumes=%u\n",mode,trial,injections,queued,tails,fault_tails,resumes);
  munmap(run,runsize);close(cpu);close(vm);munmap(mem,size);
  return injections==1&&queued==1&&tails==1&&fault_tails==1&&resumes==1;
}
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  int kvm=open("/dev/kvm",O_RDWR);checked(kvm>=0,"open kvm");
  int version=ioctl(kvm,KVM_GET_API_VERSION,0);printf("KVM_API=%d\n",version);checked(version==12,"KVM API");
  std::ifstream f(argv[1],std::ios::binary);std::vector<char> code((std::istreambuf_iterator<char>(f)),{});
  checked(!code.empty()&&code.size()<0x10000,"guest input");
  for(unsigned mode=0;mode<2;mode++)for(unsigned trial=0;trial<32;trial++)if(!guest(kvm,code,mode,trial))return 1;
  close(kvm);return 0;
}

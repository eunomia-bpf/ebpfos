// SPDX-License-Identifier: GPL-2.0
// Native KVM carrier: real NMIs during SYSCALL handoff, with user-stack snapshots.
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
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  int kvm=open("/dev/kvm",O_RDWR);checked(kvm>=0,"open kvm");
  int version=ioctl(kvm,KVM_GET_API_VERSION,0);printf("KVM_API=%d\n",version);checked(version==12,"KVM API");
  int vm=ioctl(kvm,KVM_CREATE_VM,0);checked(vm>=0,"create VM");
  constexpr unsigned size=2<<20;
  auto *mem=static_cast<unsigned char *>(mmap(nullptr,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));checked(mem!=MAP_FAILED,"memory");
  kvm_userspace_memory_region region={};region.memory_size=size;region.userspace_addr=(unsigned long)mem;checked(!ioctl(vm,KVM_SET_USER_MEMORY_REGION,&region),"register memory");
  std::ifstream f(argv[1],std::ios::binary);std::vector<char> code((std::istreambuf_iterator<char>(f)),{});checked(!code.empty()&&code.size()<0x10000,"guest input");memcpy(mem+0x10000,code.data(),code.size());
  auto table=[&](unsigned at){return reinterpret_cast<unsigned long long *>(mem+at);};
  table(0x1000)[0]=0x2007;table(0x2000)[0]=0x3007;table(0x3000)[0]=0x5007;
  table(0x4000)[0]=0x6007;table(0x6000)[0]=0x7007;table(0x7000)[0]=0xa007;
  for(unsigned i=0;i<512;i++)table(0x5000)[i]=table(0xa000)[i]=(i*4096)|7;
  // The same GS virtual address reaches another page under the user root.
  table(0xa000)[0x30]=0x70007;
  // Flat GDT descriptors are needed when IRETQ reloads CS/SS.
  auto *gdt=reinterpret_cast<unsigned long long *>(mem+0x8000);
  gdt[0]=0;gdt[1]=0x00af9b000000ffffULL;gdt[2]=0x00cf93000000ffffULL;
  gdt[3]=0x00cff3000000ffffULL;gdt[4]=0x00affb000000ffffULL;
  gdt[5]=103ULL|(0xb000ULL<<16)|(0x89ULL<<40);gdt[6]=0;
  int cpu=ioctl(vm,KVM_CREATE_VCPU,0);checked(cpu>=0,"create CPU");
  kvm_sregs s={};checked(!ioctl(cpu,KVM_GET_SREGS,&s),"get registers");
  s.gdt.base=0x8000;s.gdt.limit=55;
  s.cr0=0x80000011;s.cr3=0x1000;s.cr4=0x20;s.efer=0x501;
  kvm_segment cs={};cs.limit=~0u;cs.selector=8;cs.type=11;cs.present=1;cs.s=1;cs.l=1;s.cs=cs;
  kvm_segment ds=cs;ds.selector=16;ds.type=3;ds.l=0;ds.db=1;s.ds=s.es=s.ss=ds;s.gs=ds;s.gs.base=0x30000;
  checked(!ioctl(cpu,KVM_SET_SREGS,&s),"set special registers");
  kvm_regs r={};r.rip=0x10000;r.rsp=0x1f0000;r.rflags=2;checked(!ioctl(cpu,KVM_SET_REGS,&r),"set registers");
  int runsize=ioctl(kvm,KVM_GET_VCPU_MMAP_SIZE,0);
  auto *run=static_cast<kvm_run *>(mmap(nullptr,runsize,PROT_READ|PROT_WRITE,MAP_SHARED,cpu,0));checked(run!=MAP_FAILED,"run map");
  fflush(stdout);
  unsigned injections=0,returns=0;
  unsigned pending_code=0;unsigned char snapshot[512]={};
  for(;;) {
    checked(!ioctl(cpu,KVM_RUN,0),"KVM_RUN");
    if(run->exit_reason==KVM_EXIT_HLT)break;
    if(run->exit_reason==KVM_EXIT_IO&&run->io.port==0xe9&&run->io.direction==KVM_EXIT_IO_OUT) {
      fwrite(reinterpret_cast<char *>(run)+run->io.data_offset,run->io.size,run->io.count,stdout);
    } else if(run->exit_reason==KVM_EXIT_IO&&(run->io.port==0xea||run->io.port==0xeb)&&
              run->io.direction==KVM_EXIT_IO_OUT&&run->io.size==1&&run->io.count==1) {
      unsigned code=*(reinterpret_cast<unsigned char *>(run)+run->io.data_offset);
      checked(code<8,"NMI point");
      kvm_regs at={};kvm_sregs special={};
      checked(!ioctl(cpu,KVM_GET_REGS,&at),"get injection registers");
      checked(!ioctl(cpu,KVM_GET_SREGS,&special),"get injection segments");
      bool before=run->io.port==0xea;
      unsigned changed=0,dirty=0;
      if(before){memcpy(snapshot,mem+0x17fe00,512);pending_code=code;}
      else{
        checked(code==pending_code,"NMI return point");
        for(unsigned i=0;i<512;i++)changed+=snapshot[i]!=mem[0x17fe00+i];
      }
      for(unsigned i=0;i<64;i++)dirty+=table(0x17fe00)[i]!=0xdedededededededeULL;
      printf("PX3_NEST_%s mode=%u stage=%u round=%u rip=%llu cs=%u ss=%u rflags=%llu gs_base=%llu cr3=%llu rsp=%llu changed_bytes=%u dirty_words=%u\n",
             before?"INJECT":"RETURN",code/4,code%4,((before?injections:returns)/4)%32,
             at.rip,special.cs.selector,special.ss.selector,at.rflags,special.gs.base,special.cr3,at.rsp,changed,dirty);
      if(before){checked(!ioctl(cpu,KVM_NMI,0),"inject NMI");injections++;}else returns++;
    } else {fprintf(stderr,"unexpected KVM exit=%u\n",run->exit_reason);return 1;}
  }
  printf("PX3_NEST_HOST injections=%u returns=%u\n",injections,returns);
  return injections==256&&returns==256 ? 0 : 1;
}

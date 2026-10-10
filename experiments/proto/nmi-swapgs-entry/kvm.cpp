// SPDX-License-Identifier: GPL-2.0
// Native KVM carrier: inject one NMI at each guest-requested entry boundary.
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
  *reinterpret_cast<unsigned long long *>(mem+0x1000)=0x2003;
  *reinterpret_cast<unsigned long long *>(mem+0x2000)=0x3003;
  *reinterpret_cast<unsigned long long *>(mem+0x3000)=0x83; // Identity-map 2 MiB.
  *reinterpret_cast<unsigned long long *>(mem+0x30000)=0x30000;
  // Flat GDT descriptors are needed when IRETQ reloads CS/SS.
  auto *gdt=reinterpret_cast<unsigned long long *>(mem+0x8000);
  gdt[0]=0;gdt[1]=0x00af9b000000ffffULL;gdt[2]=0x00cf93000000ffffULL;
  int cpu=ioctl(vm,KVM_CREATE_VCPU,0);checked(cpu>=0,"create CPU");
  kvm_sregs s={};checked(!ioctl(cpu,KVM_GET_SREGS,&s),"get registers");
  s.gdt.base=0x8000;s.gdt.limit=23;
  s.cr0=0x80000011;s.cr3=0x1000;s.cr4=0x20;s.efer=0x500;
  kvm_segment cs={};cs.limit=~0u;cs.selector=8;cs.type=11;cs.present=1;cs.s=1;cs.l=1;s.cs=cs;
  kvm_segment ds=cs;ds.selector=16;ds.type=3;ds.l=0;ds.db=1;s.ds=s.es=s.ss=ds;s.gs=ds;s.gs.base=0x30000;
  checked(!ioctl(cpu,KVM_SET_SREGS,&s),"set special registers");
  kvm_regs r={};r.rip=0x10000;r.rsp=0x1f0000;r.rflags=2;checked(!ioctl(cpu,KVM_SET_REGS,&r),"set registers");
  int runsize=ioctl(kvm,KVM_GET_VCPU_MMAP_SIZE,0);
  auto *run=static_cast<kvm_run *>(mmap(nullptr,runsize,PROT_READ|PROT_WRITE,MAP_SHARED,cpu,0));checked(run!=MAP_FAILED,"run map");
  fflush(stdout);
  unsigned injections=0;
  for(;;) {
    checked(!ioctl(cpu,KVM_RUN,0),"KVM_RUN");
    if(run->exit_reason==KVM_EXIT_HLT)break;
    if(run->exit_reason==KVM_EXIT_IO&&run->io.port==0xe9&&run->io.direction==KVM_EXIT_IO_OUT) {
      fwrite(reinterpret_cast<char *>(run)+run->io.data_offset,run->io.size,run->io.count,stdout);
    } else if(run->exit_reason==KVM_EXIT_IO&&run->io.port==0xea&&
              run->io.direction==KVM_EXIT_IO_OUT&&run->io.size==1&&run->io.count==1) {
      unsigned code=*(reinterpret_cast<unsigned char *>(run)+run->io.data_offset);
      checked(code<8,"NMI request");
      kvm_regs at={};kvm_sregs special={};
      checked(!ioctl(cpu,KVM_GET_REGS,&at),"get injection registers");
      checked(!ioctl(cpu,KVM_GET_SREGS,&special),"get injection segments");
      printf("PX3_NMI_INJECT mode=%u stage=%u round=%u rip=%llu cs=%u rflags=%llu gs_base=%llu\n",
             code/4,code%4,(injections/4)%32,at.rip,special.cs.selector,at.rflags,special.gs.base);
      checked(!ioctl(cpu,KVM_NMI,0),"inject NMI");injections++;
    } else {fprintf(stderr,"unexpected KVM exit=%u\n",run->exit_reason);return 1;}
  }
  printf("PX3_NMI_HOST injections=%u\n",injections);
  return injections==256 ? 0 : 1;
}

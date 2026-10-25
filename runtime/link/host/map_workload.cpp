// SPDX-License-Identifier: GPL-2.0-only
// Exercise ordinary kernel map allocation, updates, lookup and deferred freeing.
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>

static int bpf(enum bpf_cmd command,union bpf_attr &attributes) {
  return syscall(__NR_bpf,command,&attributes,sizeof(attributes));
}
int main() {
  constexpr unsigned batches=4,count=32,entries=512,bytes=4096;
  std::array<int,count> maps;maps.fill(-1);
  std::array<uint32_t,bytes/sizeof(uint32_t)> value{},observed{};
  auto cleanup=[&] {for(int &fd:maps)if(fd>=0){close(fd);fd=-1;}};
  for(unsigned batch=0;batch<batches;++batch) {
    for(unsigned i=0;i<count;++i) {
      union bpf_attr create={};create.map_type=BPF_MAP_TYPE_ARRAY;
      create.key_size=4;create.value_size=bytes;create.max_entries=entries;
      int fd=bpf(BPF_MAP_CREATE,create);
      if(fd<0){perror("map create");cleanup();return 1;}maps[i]=fd;
      unsigned key=(batch*count+i)%entries;
      for(unsigned j=0;j<value.size();++j)value[j]=(batch+1)*65537U+i*257U+j;
      union bpf_attr update={};update.map_fd=fd;update.key=reinterpret_cast<uint64_t>(&key);
      update.value=reinterpret_cast<uint64_t>(value.data());update.flags=BPF_ANY;
      if(bpf(BPF_MAP_UPDATE_ELEM,update)){perror("map update");cleanup();return 2;}
      union bpf_attr lookup={};lookup.map_fd=fd;lookup.key=reinterpret_cast<uint64_t>(&key);
      lookup.value=reinterpret_cast<uint64_t>(observed.data());
      if(bpf(BPF_MAP_LOOKUP_ELEM,lookup)||observed!=value){perror("map lookup");cleanup();return 3;}
    }
    cleanup();
    // Let ordinary RCU/workqueue freeing progress before the next batch.
    // This delay is workload pacing, not a proof of kernel quiescence.
    usleep(150000);
  }
  printf("map-workload maps=%u checked-values=%u\n",batches*count,batches*count);
}

#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <utility>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
extern "C" {
#define data native_data
#include "shared.h"
#undef data
volatile Data native_data={};
int raw1_entry(void *);
int checked1_entry(void *);
int checked4_entry(void *);
int checked16_entry(void *);
int checked40_entry(void *);
}
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) { perror("writeFile"); exit(2); }
}
static void dump(int fd, bpf_object *object, const std::string &prefix) {
  bpf_prog_info sizes = {}; unsigned size = sizeof(sizes);
  if (bpf_obj_get_info_by_fd(fd, &sizes, &size)) { perror("info sizes"); exit(4); }
  std::vector<unsigned char> jit(sizes.jited_prog_len), xlated(sizes.xlated_prog_len);
  std::vector<uint32_t> lengths(sizes.nr_jited_func_lens);
  std::vector<uint64_t> addresses(sizes.nr_jited_ksyms);
  std::vector<bpf_func_info> functions(sizes.nr_func_info);
  bpf_prog_info info = {};
  info.jited_prog_len = jit.size(); info.jited_prog_insns = uintptr_t(jit.data());
  info.xlated_prog_len = xlated.size(); info.xlated_prog_insns = uintptr_t(xlated.data());
  info.nr_jited_func_lens = lengths.size(); info.jited_func_lens = uintptr_t(lengths.data());
  info.nr_jited_ksyms = addresses.size(); info.jited_ksyms = uintptr_t(addresses.data());
  info.nr_func_info = functions.size(); info.func_info_rec_size = sizeof(bpf_func_info);
  info.func_info = uintptr_t(functions.data()); size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) { perror("info bytes"); exit(5); }
  if (!info.jited_prog_len || info.nr_jited_func_lens != info.nr_jited_ksyms ||
      info.nr_func_info != info.nr_jited_func_lens) exit(6);
  writeFile(prefix + ".xlated", xlated.data(), info.xlated_prog_len);
  FILE *meta = fopen((prefix + ".meta.json").c_str(), "w"); if (!meta) exit(2);
  fprintf(meta, "{\"translated_slots\":%u,\"jit_bytes\":%u,\"functions\":[",
          info.xlated_prog_len / 8, info.jited_prog_len);
  size_t offset = 0;
  for (unsigned i = 0; i < info.nr_jited_func_lens; ++i) {
    if (offset + lengths[i] > info.jited_prog_len) exit(6);
    auto *type = btf__type_by_id(bpf_object__btf(object), functions[i].type_id);
    const char *name = type ? btf__name_by_offset(bpf_object__btf(object), type->name_off) : "";
    writeFile(prefix + ".f" + std::to_string(i) + ".bin", jit.data() + offset, lengths[i]);
    fprintf(meta, "%s{\"index\":%u,\"name\":\"%s\",\"bpf_offset\":%u,\"address\":%llu,\"bytes\":%u}",
            i ? "," : "", i, name ? name : "", functions[i].insn_off,
            (unsigned long long)addresses[i], lengths[i]);
    offset += lengths[i];
  }
  fputs("]}\n", meta); fclose(meta);
  if (offset != info.jited_prog_len) exit(6);
}
static Data input(unsigned cohort, unsigned distribution, unsigned pattern) {
  Data result = {}; result.observed = ~0UL;
  std::array<unsigned,64> order;
  for (unsigned i=0;i<64;++i) order[i]=i;
  std::mt19937_64 random(0x72616e646f6d0701ULL+cohort);
  for (unsigned i=63;i;--i) std::swap(order[i],order[std::uniform_int_distribution<unsigned>(0,i)(random)]);
  for (unsigned i=0;i<256;++i) {
    unsigned base=order[i%64],target=base<57?0:1+base-57;
    if (distribution && (target==0 || target==7)) target=7-target;
    result.inputs[i]={cohort?112UL:0UL,base%4==0?0UL:base%4==1?1UL:base%4==2?~0UL:0x9e3779b97f4a7c15UL,target};
  }
  std::mt19937_64 walk(0x72616e646f6d0a01ULL);
  for(unsigned i=0;i<256;++i) {
    unsigned char choices[4]={0,1,static_cast<unsigned char>(i&1),static_cast<unsigned char>(walk()&1)};
    result.commands[i]=choices[pattern];
  }
  return result;
}
static Data oracle(Data value,unsigned visits,unsigned *final_index=nullptr) {
  unsigned index=0;value.result=0;value.observed=~0UL;
  for(unsigned cursor=0;cursor<visits;++cursor) {
    auto in=value.inputs[index];auto p=in.selector&7;auto n=in.count&127;auto x=in.seed^MIX(p);
    for(unsigned long j=0;j<n;++j) {x=x*1664525UL+1013904223UL;value.observed=x;}
    value.result+=x+TAG(p);index=(index+((value.commands[cursor]&1)?-1U:1U))&255;
  }
  if(final_index) *final_index=index;
  return value;
}
static void install(const Data &value) {memcpy(const_cast<Data *>(&native_data),&value,sizeof(value));}
static Data snapshot() {Data value;memcpy(&value,const_cast<const Data *>(&native_data),sizeof(value));return value;}
static bool unchanged(const Data &value,const Data &source) {
  return !memcmp(value.inputs,source.inputs,sizeof(value.inputs)) && !memcmp(value.commands,source.commands,sizeof(value.commands)) && value.records==source.records;
}
static constexpr std::array<const char *,5> names={"raw1","checked1","checked4","checked16","checked40"};
static constexpr std::array<unsigned,5> quanta={1,1,4,16,40};
using NativeEntry=int (*)(void *);
static constexpr std::array<NativeEntry,5> native_entries={raw1_entry,checked1_entry,checked4_entry,checked16_entry,checked40_entry};
static bool boundary(const Data &actual,const Data &source,unsigned cursor) {
  unsigned index;auto expected=oracle(source,cursor,&index);
  return actual.result==expected.result && actual.observed==expected.observed &&
    actual.state.sum==expected.result && actual.state.cursor==cursor && actual.state.index==index &&
    actual.state.end==source.state.end && unchanged(actual,source);
}
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  std::string prefix=argv[2];unsigned admitted=0,native_checks=0,bpf_checks=0,native_boundaries=0,bpf_boundaries=0,negatives=0;
  for(unsigned form=0;form<names.size();++form) {
    std::vector<char> log(8*1024*1024);
    bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;
    auto *object=bpf_object__open_file(argv[1],&opts);if(libbpf_get_error(object))return 3;
    bpf_program *program;std::string entry=std::string(names[form])+"_entry";
    bpf_object__for_each_program(program,object) bpf_program__set_autoload(program,std::string(bpf_program__name(program))==entry);
    errno=0;int rc=bpf_object__load(object),saved_errno=errno;
    writeFile(prefix+"."+names[form]+".verifier",log.data(),strnlen(log.data(),log.size()));
    printf("load entry=%s rc=%d errno=%d\n",names[form],rc,saved_errno);
    int fd=-1,map=-1,attach=-1;
    if(!rc) {
      ++admitted;program=bpf_object__find_program_by_name(object,entry.c_str());fd=bpf_program__fd(program);
      auto *data_map=bpf_object__find_map_by_name(object,".data");if(!data_map)return 4;map=bpf_map__fd(data_map);
      dump(fd,object,prefix+"."+names[form]);attach=bpf_raw_tracepoint_open("sys_enter",fd);if(attach<0)return 5;
    }
    unsigned long ctx[2]={0,39};unsigned key=0;
    for(unsigned c=0;c<2;++c) for(unsigned d=0;d<2;++d) for(unsigned pattern=0;pattern<4;++pattern) {
      unsigned nb=0,bb=0,nc=0,bc=0;
      for(unsigned n=0;n<256;++n) {
        Data source=input(c,d,pattern);source.records=n;source.state={0,0,0,n};
        install(source);unsigned cursor=0;
        do {
          native_entries[form](ctx);cursor=std::min(n,cursor+quanta[form]);
          if(!boundary(snapshot(),source,cursor))return 6;
          ++native_boundaries;++nb;
        } while(cursor<n);
        // A completed continuation must accept another entry without repeating work.
        native_entries[form](ctx);if(!boundary(snapshot(),source,n))return 7;++native_boundaries;++nb;
        ++native_checks;++nc;
        if(fd<0)continue;
        if(bpf_map_update_elem(map,&key,&source,BPF_ANY))return 8;
        cursor=0;
        do {
          syscall(SYS_getpid);cursor=std::min(n,cursor+quanta[form]);Data actual;
          if(bpf_map_lookup_elem(map,&key,&actual) || !boundary(actual,source,cursor))return 9;
          ++bpf_boundaries;++bb;
        } while(cursor<n);
        syscall(SYS_getpid);Data actual;
        if(bpf_map_lookup_elem(map,&key,&actual) || !boundary(actual,source,n))return 10;++bpf_boundaries;++bb;
        ++bpf_checks;++bc;
      }
      printf("check entry=%s cohort=%u distribution=%u pattern=%u counts=256 native_matches=%u bpf_matches=%u native_boundaries=%u bpf_boundaries=%u\n",names[form],c,d,pattern,nc,bc,nb,bb);
    }
    if(form && fd>=0) {
      std::array<std::pair<unsigned,unsigned>,5> malformed={{{1,0},{256,255},{0,256},{0,~0U},{~0U,255}}};
      for(unsigned i=0;i<malformed.size();++i) {
        Data source=input(1,0,0);source.records=44;source.result=0x98765432;source.state={123,malformed[i].first,17,malformed[i].second};
        install(source);native_entries[form](ctx);auto native=snapshot();if(memcmp(&native,&source,sizeof(source)))return 11;
        if(bpf_map_update_elem(map,&key,&source,BPF_ANY))return 12;
        syscall(SYS_getpid);Data actual;if(bpf_map_lookup_elem(map,&key,&actual) || memcmp(&actual,&source,sizeof(source)))return 13;
        ++negatives;
        printf("negative entry=%s case=%u cursor=%u end=%u unchanged=1\n",names[form],i,source.state.cursor,source.state.end);
      }
    }
    if(attach>=0)close(attach);bpf_object__close(object);
  }
  std::string summary="{\"rc\":0,\"stage\":\"bpf-record-loop-continuation\",\"admitted\":"+std::to_string(admitted)+",\"correct_batches\":"+std::to_string(bpf_checks)+",\"native_batches\":"+std::to_string(native_checks)+",\"native_boundaries\":"+std::to_string(native_boundaries)+",\"bpf_boundaries\":"+std::to_string(bpf_boundaries)+",\"negatives\":"+std::to_string(negatives)+"}\n";
  writeFile(prefix+".json",summary.data(),summary.size());
  // WK transport expects a combined verifier log as well as the complete individual logs.
  const char *done="scoped continuation checks complete\n";writeFile(prefix+".verifier",done,strlen(done));return 0;
}

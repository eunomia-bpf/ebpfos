// SPDX-License-Identifier: GPL-2.0-only
// Separate Linux native oracle or ordinary libbpf test-run, with every private
// object byte read back. Only declared graph pointer slots are normalized.
#ifndef NATIVE_ORACLE
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdarg>
static int diagnostic(libbpf_print_level,const char *format,va_list args);
#else
extern "C" unsigned char io[];
extern "C" int packet(void *);
#endif
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <fstream>
#include <string>
struct Object {unsigned long offset,bytes,fill;int input=-1;};
#ifndef NATIVE_ORACLE
static int diagnostic(libbpf_print_level,const char *format,va_list args) {
  return std::vfprintf(stderr,format,args);
}
#endif
int main(int argc,char **argv) {
#ifdef NATIVE_ORACLE
  if(argc!=3)return 2;const char *requestsPath=argv[1],*layoutPath=argv[2];
#else
  if(argc!=4 && argc!=5)return 2;const char *requestsPath=argv[2],*layoutPath=argv[3];
#endif
  unsigned long stateBytes=0,header=0,objectsCount=0;bool pointerResult=false;
  std::ifstream layout(layoutPath);std::string kind;std::vector<Object> objects;std::vector<unsigned long> pointers,alignments;
  while(layout>>kind) {
    if(kind=="state")layout>>stateBytes>>header>>objectsCount;
    else if(kind=="object") {Object object{};layout>>object.offset>>object.bytes>>object.fill;objects.push_back(object);alignments.push_back(8);}
    else if(kind=="fill_word") {
      unsigned index=0,input=0;layout>>index>>input;
      if(index>=objects.size() || input>=5)return 3;
      objects[index].input=int(input);
    }
    else if(kind=="alignment") {
      unsigned index=0;unsigned long alignment=0;layout>>index>>alignment;
      if(index>=alignments.size()||!alignment||(alignment&(alignment-1)))return 3;
      alignments[index]=alignment;
    }
    else if(kind=="result_pointer") {unsigned value=0;layout>>value;pointerResult=value;}
    else if(kind=="pointer") {unsigned long offset=0;layout>>offset;pointers.push_back(offset);}
    else return 3;
  }
  if(!stateBytes || stateBytes%8 || stateBytes>2*1024*1024 || header!=48+8*objectsCount || objects.size()!=objectsCount)return 3;
#ifndef NATIVE_ORACLE
  std::vector<char> log(16*1024*1024);libbpf_set_print(diagnostic);
  bpf_object_open_opts options{};options.sz=sizeof(options);
  // Execution receipts need summary diagnostics; whole-image admission records
  // retain detailed per-function logs in the batch loader. A full diagnostic
  // buffer can otherwise refuse a program after successful verification.
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=1;
  bpf_object *object=bpf_object__open_file(argv[1],&options);if(libbpf_get_error(object))return 4;
  auto *program=bpf_object__find_program_by_name(object,"packet");if(!program)return 5;
  bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,1);
  bool aligned=false;for(unsigned long alignment:alignments)aligned|=alignment>8;
  if(aligned) {
    // Mappable array values are page-aligned; ordinary array values only
    // promise eight bytes. The source fixture's object offsets honor its DI.
    bpf_map *candidate;
    bpf_object__for_each_map(candidate,object)
      if(bpf_map__value_size(candidate)==stateBytes&&std::strstr(bpf_map__name(candidate),".bss.wkio"))
        if(bpf_map__set_map_flags(candidate,bpf_map__map_flags(candidate)|BPF_F_MMAPABLE))return 7;
  }
  int rc=bpf_object__load(object);FILE *trace=std::fopen("/verifier.log","w");
  if(trace){std::fwrite(log.data(),1,strnlen(log.data(),log.size()),trace);std::fclose(trace);}
  if(rc){std::fprintf(stderr,"load_rc=%d\n",rc);return 6;}
  if(argc==5 && !std::strcmp(argv[4],"--load-only")){bpf_object__close(object);return 0;}
  bpf_map *map=nullptr,*candidate;
  bpf_object__for_each_map(candidate,object)
    if(bpf_map__value_size(candidate)==stateBytes && std::strstr(bpf_map__name(candidate),".bss.wkio"))map=candidate;
  if(!map)return 7;
#endif
  FILE *requests=std::fopen(requestsPath,"r");if(!requests)return 8;
  std::vector<unsigned long> state(stateBytes/8);unsigned key=0,count=0;unsigned long context=0;
  while(std::fscanf(requests,"%lu %lu %lu %lu %lu",&state[0],&state[1],&state[2],&state[3],&state[4])==5) {
    std::memset(state.data()+5,0,stateBytes-40);
    auto *bytes=reinterpret_cast<unsigned char *>(state.data())+header;
    for(auto object:objects)std::memset(bytes+object.offset,object.input<0 ? object.fill : state[object.input]&255,object.bytes);
#ifdef NATIVE_ORACLE
    std::memcpy(io,state.data(),stateBytes);if(packet(nullptr))return 10;std::memcpy(state.data(),io,stateBytes);
#else
    if(bpf_map_update_elem(bpf_map__fd(map),&key,state.data(),BPF_ANY))return 9;
    bpf_test_run_opts test{};test.sz=sizeof(test);test.ctx_in=&context;test.ctx_size_in=sizeof(context);
    rc=bpf_prog_test_run_opts(bpf_program__fd(program),&test);
    if(rc || test.retval){std::fprintf(stderr,"run_rc=%d retval=%u\n",rc,test.retval);return 10;}
    if(bpf_map_lookup_elem(bpf_map__fd(map),&key,state.data()))return 11;
#endif
    for(unsigned i=0;i<objects.size();++i)if(state[6+i]&(alignments[i]-1)) {
      std::fprintf(stderr,"object_alignment_mismatch object=%u alignment=%lu\n",i,alignments[i]);return 12;
    }
    auto normalized=[&](unsigned long value) {
      if(value)for(unsigned i=0;i<objects.size();++i) {
        unsigned long delta=value-state[6+i];
        if(delta<objects[i].bytes)return (static_cast<unsigned long>(i+1)<<48)|delta;
      }
      return value;
    };
    if(pointerResult)state[5]=normalized(state[5]);
    for(unsigned long offset:pointers) {
      unsigned long value=0;std::memcpy(&value,bytes+offset,8);value=normalized(value);
      std::memcpy(bytes+offset,&value,8);
    }
    std::printf("%u:%lu:",count,state[5]);
    for(auto object:objects)for(unsigned long i=0;i<object.bytes;++i)std::printf("%02x",bytes[object.offset+i]);
    std::putchar('\n');++count;
  }
  std::fflush(stdout);std::fclose(requests);
#ifndef NATIVE_ORACLE
  bpf_object__close(object);
#endif
  std::fprintf(stderr,"executed=%u\n",count);return count ? 0 : 12;
}

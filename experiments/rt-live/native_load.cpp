// SPDX-License-Identifier: GPL-2.0-only
// Recheck one complete component under its non-sleepable native-call context.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include "../../tools/componentizer/idioms/field_authority.h"
struct Fields{const btf *types;ebpfos_field_authority *authority;};
static int fields(bpf_program *,bpf_prog_load_opts *options,long cookie){
 auto &f=*reinterpret_cast<Fields*>(cookie);options->prog_flags&=~BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(f.types,options,f.authority);
}
int main(int argc,char**argv){
 if(argc!=5)return 2;
 auto file=llvm::MemoryBuffer::getFile(argv[4]);if(!file)return 3;
 auto json=llvm::json::parse((*file)->getBuffer());if(!json)return 3;
 auto *root=json->getAsObject();auto *cells=root?root->getArray("cells"):nullptr;if(!cells || cells->empty())return 3;
 auto name=(*cells)[0].getAsObject()->getString("function");if(!name)return 3;
 Fields f{};if(ebpfos_field_authority_open(argv[3],&f.authority))return 4;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.cookie=reinterpret_cast<long>(&f),.prog_prepare_load_fn=fields);
 int h=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,&handler);if(h<0)return 4;
 std::vector<char> log(16<<20);LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&opts);int rc=libbpf_get_error(object);
 if(!rc){f.types=bpf_object__btf(object);bpf_program *program;bpf_map *map;
  bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);
  bpf_object__for_each_program(program,object){rc=bpf_program__set_attach_target(program,0,name->str().c_str());if(rc)break;}
  if(!rc)rc=bpf_object__load(object);
 }
 std::string prefix=argv[2];std::ofstream(prefix+".verifier")<<log.data();
 std::ofstream(prefix+".json")<<"{\"rc\":"<<rc<<",\"expected_type\":\"native_replace\",\"sleepable\":false,\"target\":\""<<name->str()<<"\",\"verifier_bytes\":"<<strlen(log.data())<<",\"full\":"<<(strlen(log.data())==log.size()-1?"true":"false")<<"}\n";
 if(object&&!libbpf_get_error(object))bpf_object__close(object);libbpf_unregister_prog_handler(h);ebpfos_field_authority_close(f.authority);return 0;
}

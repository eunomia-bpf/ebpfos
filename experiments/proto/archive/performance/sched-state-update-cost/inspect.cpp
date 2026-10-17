// SPDX-License-Identifier: GPL-2.0-only
// Generate diagnostic declarations; never modify the shared LLVM module.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/Support/SourceMgr.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <cstring>
using namespace llvm;
static const btf_type *base(btf *b,unsigned id){for(unsigned n=0;n<32;n++){auto *t=btf__type_by_id(b,id);if(!t)return nullptr;if(!btf_is_mod(t)&&!btf_is_typedef(t)&&!btf_is_type_tag(t))return t;id=t->type;}return nullptr;}
static std::string spelling(btf *b,unsigned id){if(!id)return "void";auto *t=base(b,id);if(!t)return {};if(btf_is_ptr(t))return "void *";if(btf_is_enum(t)&&t->size==4)return "unsigned int";if(!btf_is_int(t))return {};if(btf_int_encoding(t)&BTF_INT_BOOL)return "bool";return t->size==4?"unsigned int":t->size==8?"U64":"";}
static unsigned field(btf *b,const char *record,const char *name){int id=btf__find_by_name_kind(b,record,BTF_KIND_STRUCT);if(id<1)return ~0U;auto *t=btf__type_by_id(b,id);for(unsigned i=0;i<btf_vlen(t);i++)if(!strcmp(name,btf__name_by_offset(b,btf_members(t)[i].name_off)))return btf_member_bit_offset(t,i)/8;return ~0U;}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 auto *b=btf__parse(argv[2],nullptr);if(libbpf_get_error(b))return 4;
 std::ifstream names(argv[3]);std::ofstream header(std::string(argv[4])+"/members.h"),layout(std::string(argv[4])+"/layout.h"),report(std::string(argv[4])+"/selection.csv");
 report<<"slot,source_id,function,native_parameters,compiled_parameters,result_bits\n";std::string id,name;unsigned slot=0;
 while(names>>id>>name){auto *f=module->getFunction(name);int tid=btf__find_by_name_kind(b,name.c_str(),BTF_KIND_FUNC);if(!f||f->isDeclaration()||tid<1)return 5;auto *proto=btf__type_by_id(b,btf__type_by_id(b,tid)->type);if(!proto||!btf_is_func_proto(proto)||f->arg_size()!=btf_vlen(proto))return 6;
  auto result=spelling(b,proto->type);if(result.empty()||result=="void *")return 7;unsigned bits=f->getReturnType()->isIntegerTy()?f->getReturnType()->getIntegerBitWidth():0;
  if((result=="void")!=f->getReturnType()->isVoidTy())return 8;std::string types,values;
  for(unsigned i=0;i<btf_vlen(proto);i++){auto t=spelling(b,btf_params(proto)[i].type);if(t.empty()||t=="void")return 9;if(i){types+=",";values+=",";}types+=t+" a"+std::to_string(i);
   values+=t=="void *"?(i==0?"object":"(void *)&((struct fixture *)object)->attr"):"("+t+")arguments["+std::to_string(slot)+"][r.input]["+std::to_string(i)+"]";
   if(t!="void *"&&!f->getArg(i)->getType()->isIntegerTy())return 10;
  }
  if(types.empty())types="void";
  header<<"MEMBER("<<slot<<','<<id<<",\""<<name<<"\","<<result<<",("<<types<<"),("<<values<<"),"<<(result!="void")<<","<<bits<<")\n";
  report<<slot<<','<<id<<','<<name<<','<<btf_vlen(proto)<<','<<f->arg_size()<<','<<bits<<'\n';slot++;
 }
 if(slot!=8)return 11;
 for(auto name:{"func_cnt","func","btf","func_info","func_info_cnt"}){auto off=field(b,"bpf_prog_aux",name);if(off==~0U)return 12;layout<<"#define AUX_"<<name<<' '<<off<<'\n';}
 for(auto name:{"aux","bpf_func"}){auto off=field(b,"bpf_prog",name);if(off==~0U)return 13;layout<<"#define PROG_"<<name<<' '<<off<<'\n';}
 for(auto record:{"rq","sugov_cpu","sched_attr","task_struct"}){int tid=btf__find_by_name_kind(b,record,BTF_KIND_STRUCT);if(tid<1)return 14;auto *t=btf__type_by_id(b,tid);layout<<"_Static_assert(sizeof(struct "<<record<<")=="<<t->size<<",\"native BTF size\");\n";
  for(unsigned i=0;i<btf_vlen(t);i++){const char *n=btf__name_by_offset(b,btf_members(t)[i].name_off);if(!*n||btf_member_bitfield_size(t,i))continue;layout<<"_Static_assert(offsetof(struct "<<record<<','<<n<<")=="<<btf_member_bit_offset(t,i)/8<<",\"native BTF field\");\n";}
 }
 btf__free(b);return 0;
}

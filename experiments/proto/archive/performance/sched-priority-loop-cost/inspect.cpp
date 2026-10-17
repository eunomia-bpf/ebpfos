// SPDX-License-Identifier: GPL-2.0-only
#define main previous_inspect_main
#include "../sched-state-update-cost/inspect.cpp"
#undef main
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;auto *b=btf__parse(argv[2],nullptr);if(libbpf_get_error(b))return 4;
 std::ifstream names(argv[3]);std::ofstream h(std::string(argv[4])+"/members.h"),layout(std::string(argv[4])+"/layout.h"),report(std::string(argv[4])+"/selection.csv");report<<"slot,source_id,function,native_parameters,native_arg_names,compiled_parameters,result_bits,packet\n";std::string id,name;unsigned slot=0;
 while(names>>id>>name){auto *f=m->getFunction(name);int tid=btf__find_by_name_kind(b,name.c_str(),BTF_KIND_FUNC);if(!f||tid<1)return 5;auto *proto=btf__type_by_id(b,btf__type_by_id(b,tid)->type);auto result=spelling(b,proto->type);if(result.empty())return 6;
  std::string nt,nv,bt,bv;SmallVector<std::string,4> vals;
  for(unsigned i=0;i<btf_vlen(proto);i++){auto t=spelling(b,btf_params(proto)[i].type);if(t.empty()||t=="void")return 7;if(i){nt+=",";nv+=",";}nt+=t+" a"+std::to_string(i);std::string v="("+t+")arguments[i][r.slot]["+std::to_string(i)+"]";vals.push_back(v);nv+=v;}
  if(nt.empty())nt="void";bool packet=f->hasFnAttribute("ebpfos.scalar-tail");SmallVector<unsigned,4> retained;
  if(packet){auto text=f->getFnAttribute("ebpfos.scalar-tail").getValueAsString();auto parts=text.split(';');if(parts.second!="0:i64;")return 8;StringRef registers=parts.first;if(!registers.consume_front("r"))return 9;while(!registers.empty()){auto part=registers.split(',');if(part.first.empty())break;unsigned n;if(part.first.getAsInteger(10,n)||n>=vals.size())return 10;retained.push_back(n);registers=part.second;}if(f->arg_size()!=retained.size()+1)return 11;}
  for(auto &arg:f->args()){unsigned i=arg.getArgNo();std::string t=arg.getType()->isPointerTy()?"void *":arg.getType()->isIntegerTy(64)?"U64":arg.getType()->isIntegerTy(32)?"unsigned int":arg.getType()->isIntegerTy(1)?"bool":"";if(t.empty())return 12;if(i){bt+=",";bv+=",";}bt+=t+" a"+std::to_string(i);if(packet&&i==retained.size())bv+="&objects[i].packet";else{unsigned original=packet?retained[i]:i;if(original>=vals.size())return 13;bv+="("+t+")"+vals[original];}}
  if(bt.empty())bt="void";unsigned bits=result=="void *"?64:f->getReturnType()->isIntegerTy()?f->getReturnType()->getIntegerBitWidth():0;if((result=="void")!=f->getReturnType()->isVoidTy())return 14;
  h<<"MEMBER("<<slot<<','<<id<<",\""<<name<<"\","<<result<<",("<<nt<<"),("<<nv<<"),("<<bt<<"),("<<bv<<"),"<<bits<<','<<(result=="void *")<<','<<(result!="void")<<")\n";report<<slot<<','<<id<<','<<name<<','<<btf_vlen(proto)<<',';for(unsigned j=0;j<btf_vlen(proto);j++)report<<btf__name_by_offset(b,btf_params(proto)[j].name_off)<<';';report<<','<<f->arg_size()<<','<<bits<<','<<packet<<'\n';slot++;
 }
 if(slot!=3)return 15;
 for(auto n:{"func_cnt","func","btf","func_info","func_info_cnt"})layout<<"#define AUX_"<<n<<' '<<field(b,"bpf_prog_aux",n)<<'\n';for(auto n:{"aux","bpf_func"})layout<<"#define PROG_"<<n<<' '<<field(b,"bpf_prog",n)<<'\n';
 for(auto record:{"rq","task_struct","rq_flags","cfs_rq","sched_entity","root_domain","cpupri"}){int tid=btf__find_by_name_kind(b,record,BTF_KIND_STRUCT);if(tid<1)return 16;auto *t=btf__type_by_id(b,tid);layout<<"_Static_assert(sizeof(struct "<<record<<")=="<<t->size<<",\"native BTF size\");\n";for(unsigned i=0;i<btf_vlen(t);i++){const char *n=btf__name_by_offset(b,btf_members(t)[i].name_off);if(!*n||btf_member_bitfield_size(t,i))continue;layout<<"_Static_assert(offsetof(struct "<<record<<','<<n<<")=="<<btf_member_bit_offset(t,i)/8<<",\"native BTF field\");\n";}}
 btf__free(b);return 0;
}

// SPDX-License-Identifier: GPL-2.0-only
#define main old_inspect_main
#include "../sched-state-update-cost/inspect.cpp"
#undef main
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto *b=btf__parse(argv[2],nullptr);if(libbpf_get_error(b))return 4;std::ofstream h(std::string(argv[3])+"/members.h"),l(std::string(argv[3])+"/layout.h");
 unsigned slot=0;for(auto name:{"place_entity","cputime_adjust"}){auto *f=m->getFunction(name);int id=btf__find_by_name_kind(b,name,BTF_KIND_FUNC);if(!f||id<1)return 5;auto *p=btf__type_by_id(b,btf__type_by_id(b,id)->type);if(!p||!btf_is_func_proto(p)||p->type||f->arg_size()!=btf_vlen(p))return 6;std::string args,values;for(unsigned i=0;i<f->arg_size();i++){auto t=spelling(b,btf_params(p)[i].type);if(i){args+=",";values+=",";}if(t.empty()||t=="void")return 7;if((t=="void *")!=f->getArg(i)->getType()->isPointerTy())return 8;args+=t+" a"+std::to_string(i);values+="("+t+")arguments[i][r.slot]["+std::to_string(i)+"]";}
 h<<"MEMBER("<<slot<<','<<slot<<",\""<<name<<"\",void,("<<args<<"),("<<values<<"),("<<args<<"),("<<values<<"),0,0,0)\n";slot++;}
 for(auto n:{"func_cnt","func","btf","func_info","func_info_cnt"})l<<"#define AUX_"<<n<<' '<<field(b,"bpf_prog_aux",n)<<'\n';for(auto n:{"aux","bpf_func"})l<<"#define PROG_"<<n<<' '<<field(b,"bpf_prog",n)<<'\n';
 for(auto record:{"cfs_rq","sched_entity","task_cputime","prev_cputime"}){int id=btf__find_by_name_kind(b,record,BTF_KIND_STRUCT);if(id<1)return 9;auto *t=btf__type_by_id(b,id);l<<"_Static_assert(sizeof(struct "<<record<<")=="<<t->size<<",\"native BTF size\");\n";for(unsigned i=0;i<btf_vlen(t);i++){auto *n=btf__name_by_offset(b,btf_members(t)[i].name_off);if(!*n||btf_member_bitfield_size(t,i))continue;l<<"_Static_assert(offsetof(struct "<<record<<','<<n<<")=="<<btf_member_bit_offset(t,i)/8<<",\"native BTF field\");\n";}}
 btf__free(b);return 0;
}

// SPDX-License-Identifier: GPL-2.0-only
// Exercise recursive types, qualifiers, arrays and parameter tags across IDs.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>
#include <sys/wait.h>
#include <unistd.h>
static void save(btf *types,const std::string &path)
{
 unsigned size;const void *raw=btf__raw_data(types,&size);
 FILE *file=fopen(path.c_str(),"wb");assert(file&&fwrite(raw,1,size,file)==size&&!fclose(file));
}
static int invoke(char *tool,const std::string &base,const std::string &extra,
                  const std::string &output,const char *name)
{
 pid_t child=fork();assert(child>=0);
 if(!child){execl(tool,tool,base.c_str(),extra.c_str(),output.c_str(),name,(char*)nullptr);_exit(127);}
 int status;assert(waitpid(child,&status,0)==child&&WIFEXITED(status));return WEXITSTATUS(status);
}
int main(int argc,char **argv)
{
 assert(argc==3);std::string dir=argv[2],basePath=dir+"/base.btf",extraPath=dir+"/extra.btf",out=dir+"/appended.btf";
 btf *base=btf__new_empty(),*extra=btf__new_empty();
 assert(!libbpf_get_error(base)&&!libbpf_get_error(extra));
 assert(btf__add_int(base,"int",4,BTF_INT_SIGNED)==1);
 assert(btf__add_func_proto(base,1)==2);
 assert(btf__add_func(base,"original",BTF_FUNC_GLOBAL,2)==3);
 assert(btf__add_int(base,"unsigned int",4,0)==4);
 assert(btf__add_int(extra,"unsigned int",4,0)==1);
 assert(btf__add_enum64(extra,"choice",8,false)==2);
 assert(!btf__add_enum64_value(extra,"chosen",7));
 assert(btf__add_const(extra,1)==3);
 assert(btf__add_array(extra,1,3,4)==4);
 assert(btf__add_struct(extra,"node",32)==5);
 assert(!btf__add_field(extra,"next",6,0,0));
 assert(!btf__add_field(extra,"values",4,64,0));
 assert(!btf__add_field(extra,"choice",2,192,0));
 assert(btf__add_ptr(extra,5)==6);
 assert(btf__add_const(extra,5)==7);
 assert(btf__add_ptr(extra,7)==8);
 assert(btf__add_func_proto(extra,1)==9);
 assert(!btf__add_func_param(extra,"node",8));
 assert(btf__add_func(extra,"added",BTF_FUNC_GLOBAL,9)==10);
 assert(btf__add_decl_tag(extra,"arg:nonnull",10,0)==11);
 save(base,basePath);save(extra,extraPath);
 assert(!invoke(argv[1],basePath,extraPath,out,"added"));
 btf *result=btf__parse(out.c_str(),nullptr);assert(!libbpf_get_error(result));
 assert(btf__type_cnt(result)==15);
 for(unsigned id=1;id<5;id++){
  auto *a=btf__type_by_id(base,id),*b=btf__type_by_id(result,id);
  assert(a->info==b->info&&a->type==b->type&&!strcmp(btf__name_by_offset(base,a->name_off),btf__name_by_offset(result,b->name_off)));
 }
 unsigned function=btf__find_by_name_kind(result,"added",BTF_KIND_FUNC);assert(function==13);
 auto *prototype=btf__type_by_id(result,btf__type_by_id(result,function)->type);
 assert(prototype->type==4&&btf_vlen(prototype)==1);
 auto *pointer=btf__type_by_id(result,btf_params(prototype)[0].type);
 auto *qualified=btf__type_by_id(result,pointer->type);assert(btf_is_const(qualified));
 auto *node=btf__type_by_id(result,qualified->type);assert(btf_is_struct(node)&&node->size==32);
 auto *next=btf__type_by_id(result,btf_members(node)[0].type);
 assert(next->type==qualified->type);
 auto *array=btf__type_by_id(result,btf_members(node)[1].type);
 assert(btf_is_array(array)&&btf_array(array)->nelems==4&&btf_array(array)->index_type==4);
 auto *tag=btf__type_by_id(result,14);
 assert(btf_is_decl_tag(tag)&&tag->type==function&&btf_decl_tag(tag)->component_idx==0);
 assert(!invoke(argv[1],basePath,extraPath,dir+"/second.btf","added"));
 assert(!invoke(argv[1],basePath,extraPath,dir+"/automatic.btf","--missing-functions"));
 btf *automatic=btf__parse((dir+"/automatic.btf").c_str(),nullptr);assert(!libbpf_get_error(automatic));
 unsigned aSize,bSize;
 const void *aRaw=btf__raw_data(result,&aSize),*bRaw=btf__raw_data(automatic,&bSize);
 assert(aSize==bSize&&!memcmp(aRaw,bRaw,aSize));btf__free(automatic);
 assert(!invoke(argv[1],out,extraPath,dir+"/nothing.btf","--missing-functions"));
 btf *nothing=btf__parse((dir+"/nothing.btf").c_str(),nullptr);assert(!libbpf_get_error(nothing));
 bRaw=btf__raw_data(nothing,&bSize);assert(aSize==bSize&&!memcmp(aRaw,bRaw,aSize));btf__free(nothing);
 assert(invoke(argv[1],out,extraPath,dir+"/duplicate.btf","added")==4);
 assert(access((dir+"/duplicate.btf").c_str(),F_OK));
 assert(invoke(argv[1],basePath,extraPath,dir+"/missing.btf","absent")==4);
 assert(access((dir+"/missing.btf").c_str(),F_OK));
 puts("recursive graph, original IDs, qualified array, argument tag and two no-output refusals pass");

 btf *vb=btf__new_empty(),*ve=btf__new_empty();
 assert(btf__add_int(vb,"long",8,BTF_INT_SIGNED)==1);
 assert(btf__add_struct(vb,"private_state",16)==2);assert(!btf__add_field(vb,"value",1,0,0));
 assert(btf__add_ptr(vb,2)==3);assert(btf__add_var(vb,"state",BTF_VAR_STATIC,3)==4);
 assert(btf__add_decl_tag(vb,"existing-authority",4,-1)==5);
 assert(btf__add_int(ve,"long",8,BTF_INT_SIGNED)==1);
 assert(btf__add_struct(ve,"private_state",24)==2);assert(!btf__add_field(ve,"value",1,128,0));
 assert(btf__add_ptr(ve,2)==3);assert(btf__add_var(ve,"state",BTF_VAR_STATIC,3)==4);
 std::string vbase=dir+"/variable-base.btf",vextra=dir+"/variable-extra.btf",vout=dir+"/variable.btf";
 save(vb,vbase);save(ve,vextra);assert(!invoke(argv[1],vbase,vextra,vout,"--update-variable=state"));
 btf *vr=btf__parse(vout.c_str(),nullptr);assert(!libbpf_get_error(vr));
 assert(btf_is_var(btf__type_by_id(vr,4))&&btf__type_by_id(vr,2)->size==16);
 auto *vp=btf__type_by_id(vr,btf__type_by_id(vr,4)->type);assert(btf_is_ptr(vp));
 auto *vs=btf__type_by_id(vr,vp->type);assert(btf_is_struct(vs)&&vs->size==24&&btf_members(vs)[0].offset==128);
 assert(btf__type_by_id(vr,5)->type==4);
 unsigned variables=0;for(unsigned id=1;id<btf__type_cnt(vr);id++)variables+=btf_is_var(btf__type_by_id(vr,id));assert(variables==1);
 assert(btf__add_ptr(vb,1)==6);save(vb,vbase);
 assert(btf__add_ptr(ve,1)==5);auto *ev=const_cast<btf_type*>(btf__type_by_id(ve,4));ev->type=5;save(ve,vextra);
 assert(!invoke(argv[1],vbase,vextra,dir+"/variable-existing-types.btf","--update-variable=state"));
 auto *zero=btf__parse((dir+"/variable-existing-types.btf").c_str(),nullptr);assert(!libbpf_get_error(zero));
 assert(btf__type_cnt(zero)==btf__type_cnt(vb)&&btf__type_by_id(zero,4)->type==6);btf__free(zero);
 assert(btf__add_str(ve,"")==0);ev=const_cast<btf_type*>(btf__type_by_id(ve,4));ev->type=2;save(ve,vextra);
 assert(invoke(argv[1],vbase,vextra,dir+"/bad-variable-extent.btf","--update-variable=state")==4);
 assert(access((dir+"/bad-variable-extent.btf").c_str(),F_OK));assert(btf__add_str(ve,"")==0);ev=const_cast<btf_type*>(btf__type_by_id(ve,4));ev->type=3;
 assert(btf__add_decl_tag(ve,"new-unchecked-contract",4,-1)>0);save(ve,vextra);
 assert(invoke(argv[1],vbase,vextra,dir+"/bad-variable-tag.btf","--update-variable=state")==4);
 assert(access((dir+"/bad-variable-tag.btf").c_str(),F_OK));
 puts("same-storage variable graph refresh, authority retention, no duplicate VAR; extent and contract refusals pass");
 btf__free(vr);btf__free(ve);btf__free(vb);
 btf__free(result);btf__free(extra);btf__free(base);return 0;
}

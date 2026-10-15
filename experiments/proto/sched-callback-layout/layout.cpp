// SPDX-License-Identifier: GPL-2.0-only
// Read-only diagnostic of RT's current entry-layout comparison. No loader or
// kernel behavior changes. "complete" adds a strict function-prototype case
// to show the next mismatch; this is a host prediction, not admission.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <string>
#include <cstring>
struct Failure{std::string path,reason;unsigned native_kind=0,compiled_kind=0;};
static const char *name(btf *b,const btf_type *t){return btf__name_by_offset(b,t->name_off);}
static bool compare(btf *a,unsigned ai,btf *b,unsigned bi,unsigned depth,bool nominal,bool complete,std::string path,Failure &failure){
 const auto *x=btf__type_by_id(a,ai),*y=btf__type_by_id(b,bi);unsigned k=x?btf_kind(x):0,l=y?btf_kind(y):0;
 auto fail=[&](const char *reason){failure={path,reason,k,l};return false;};
 if(!ai||!bi)return ai==bi?true:fail("void_mismatch");if(!x||!y||depth>64)return fail("missing_type_or_depth");
 auto record=[](unsigned n){return n==BTF_KIND_STRUCT||n==BTF_KIND_UNION||n==BTF_KIND_FWD;};
 if(nominal&&record(k)&&record(l)){bool u=k==BTF_KIND_UNION||(k==BTF_KIND_FWD&&btf_kflag(x)),v=l==BTF_KIND_UNION||(l==BTF_KIND_FWD&&btf_kflag(y));return u==v&&!strcmp(name(a,x),name(b,y))?true:fail("nominal_record_mismatch");}
 if(k==BTF_KIND_TYPEDEF)return compare(a,x->type,b,bi,depth+1,nominal,complete,path,failure);
 if(l==BTF_KIND_TYPEDEF)return compare(a,ai,b,y->type,depth+1,nominal,complete,path,failure);
 if(k!=l)return fail("kind_mismatch");
 if((k==BTF_KIND_STRUCT||k==BTF_KIND_UNION||k==BTF_KIND_TYPE_TAG)&&strcmp(name(a,x),name(b,y)))return fail("name_mismatch");
 switch(k){
 case BTF_KIND_CONST:case BTF_KIND_VOLATILE:case BTF_KIND_RESTRICT:case BTF_KIND_TYPE_TAG:return compare(a,x->type,b,y->type,depth+1,nominal,complete,path,failure);
 case BTF_KIND_PTR:return compare(a,x->type,b,y->type,depth+1,true,complete,path+"*",failure);
 case BTF_KIND_STRUCT:case BTF_KIND_UNION:
  if(x->size!=y->size)return fail("record_size");if(nominal)return true;if(btf_vlen(x)!=btf_vlen(y))return fail("member_count");
  for(unsigned i=0;i<btf_vlen(x);i++){auto &p=btf_members(x)[i],&q=btf_members(y)[i];std::string field=path+"."+btf__name_by_offset(a,p.name_off);
   if(strcmp(btf__name_by_offset(a,p.name_off),btf__name_by_offset(b,q.name_off))||btf_member_bit_offset(x,i)!=btf_member_bit_offset(y,i)||btf_member_bitfield_size(x,i)!=btf_member_bitfield_size(y,i)){failure={field,"field_layout",k,l};return false;}
   if(!compare(a,p.type,b,q.type,depth+1,false,complete,field,failure))return false;
  }return true;
 case BTF_KIND_ARRAY:if(btf_array(x)->nelems!=btf_array(y)->nelems)return fail("array_extent");return compare(a,btf_array(x)->type,b,btf_array(y)->type,depth+1,false,complete,path+"[]",failure);
 case BTF_KIND_INT:return x->size==y->size&&*(const unsigned*)(x+1)==*(const unsigned*)(y+1)?true:fail("integer_encoding");
 case BTF_KIND_ENUM:case BTF_KIND_ENUM64:return x->size==y->size&&btf_kflag(x)==btf_kflag(y)?true:fail("enum_encoding");
 case BTF_KIND_FUNC_PROTO:
  if(!complete)return fail("unsupported_function_prototype");
  if(btf_vlen(x)!=btf_vlen(y))return fail("prototype_count");
  if(!compare(a,x->type,b,y->type,depth+1,false,complete,path+".return",failure))return false;
  for(unsigned i=0;i<btf_vlen(x);i++)if(!compare(a,btf_params(x)[i].type,b,btf_params(y)[i].type,depth+1,false,complete,path+".arg"+std::to_string(i),failure))return false;
  return true;
 default:return fail("unsupported_kind");
 }
}
static const btf_type *base(btf *b,unsigned id){for(unsigned i=0;i<32;i++){auto *t=btf__type_by_id(b,id);if(!t)return nullptr;if(!btf_is_mod(t)&&!btf_is_typedef(t))return t;id=t->type;}return nullptr;}
int main(int argc,char **argv){
 if(argc!=4)return 2;auto *a=btf__parse(argv[1],nullptr),*b=btf__parse(argv[2],nullptr);if(libbpf_get_error(a)||libbpf_get_error(b))return 3;std::ifstream selection(argv[3]);std::string function;
 printf("function,mode,compatible,path,reason,native_kind,compiled_kind\n");
 while(selection>>function){int ai=btf__find_by_name_kind(a,function.c_str(),BTF_KIND_FUNC),bi=btf__find_by_name_kind(b,function.c_str(),BTF_KIND_FUNC);if(ai<1||bi<1)return 4;auto *x=btf__type_by_id(a,btf__type_by_id(a,ai)->type),*y=btf__type_by_id(b,btf__type_by_id(b,bi)->type);if(!btf_is_func_proto(x)||!btf_is_func_proto(y)||btf_vlen(x)!=btf_vlen(y))return 5;
  for(bool complete:{false,true}){Failure failure;bool ok=true;
   for(unsigned i=0;i<btf_vlen(x)&&ok;i++){unsigned u=btf_params(x)[i].type,v=btf_params(y)[i].type;auto *p=base(a,u),*q=base(b,v);
    if(!p||!q)return 6;
    if(btf_is_ptr(p)&&btf_is_int(q)&&q->size==8)continue;
    if(btf_is_ptr(p)&&btf_is_ptr(q))ok=compare(a,p->type,b,q->type,0,false,complete,"arg"+std::to_string(i),failure);
    else if(btf_is_int(p)||btf_is_enum(p)||btf_is_enum64(p))ok=(btf_is_int(q)||btf_is_enum(q)||btf_is_enum64(q))&&p->size==q->size;
    else ok=false;
   }
   printf("%s,%s,%u,%s,%s,%u,%u\n",function.c_str(),complete?"strict_prototype_model":"current",ok,failure.path.c_str(),failure.reason.c_str(),failure.native_kind,failure.compiled_kind);
  }
 }btf__free(a);btf__free(b);return 0;
}

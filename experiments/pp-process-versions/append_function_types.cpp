// SPDX-License-Identifier: GPL-2.0-only
// Append original function prototypes and their complete type closures while
// retaining every existing image type ID. No layouts or contracts are inferred.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <functional>
#include <map>
#include <set>
#include <string>
#include <vector>

static bool references(btf_type *type,const std::function<void(unsigned &)> &visit)
{
 switch(btf_kind(type)){
 case BTF_KIND_PTR:case BTF_KIND_TYPEDEF:case BTF_KIND_VOLATILE:
 case BTF_KIND_CONST:case BTF_KIND_RESTRICT:case BTF_KIND_FUNC:
 case BTF_KIND_VAR:case BTF_KIND_DECL_TAG:case BTF_KIND_TYPE_TAG:
  visit(type->type);break;
 case BTF_KIND_ARRAY:{auto *a=btf_array(type);visit(a->type);visit(a->index_type);break;}
 case BTF_KIND_STRUCT:case BTF_KIND_UNION:
  for(unsigned i=0;i<btf_vlen(type);i++)visit(btf_members(type)[i].type);
  break;
 case BTF_KIND_FUNC_PROTO:
  visit(type->type);for(unsigned i=0;i<btf_vlen(type);i++)visit(btf_params(type)[i].type);
  break;
 case BTF_KIND_INT:case BTF_KIND_ENUM:case BTF_KIND_FWD:
 case BTF_KIND_FLOAT:case BTF_KIND_ENUM64:break;
 default:return false;
 }
 return true;
}
int main(int argc,char **argv)
{
 if(argc<5){fprintf(stderr,"usage: append_function_types base extra output function...|--missing-functions\n");return 2;}
 btf *base=btf__parse(argv[1],nullptr),*extra=btf__parse(argv[2],nullptr);
 if(libbpf_get_error(base)||libbpf_get_error(extra))return 3;
 std::set<unsigned> closure;bool valid=true;
 std::function<void(unsigned)> collect=[&](unsigned id){
  if(!id||!closure.insert(id).second)return;
  auto *type=const_cast<btf_type*>(btf__type_by_id(extra,id));
  if(!type||!references(type,[&](unsigned &child){collect(child);}))valid=false;
 };
 std::vector<std::string> names;
 if(argc==5&&!strcmp(argv[4],"--missing-functions")){
  std::set<std::string> existing;
  for(unsigned id=1;id<btf__type_cnt(base);id++){
   auto *type=btf__type_by_id(base,id);
   if(btf_is_func(type))existing.insert(btf__name_by_offset(base,type->name_off));
  }
  for(unsigned id=1;id<btf__type_cnt(extra);id++){
   auto *type=btf__type_by_id(extra,id);
   if(!btf_is_func(type))continue;
   std::string name=btf__name_by_offset(extra,type->name_off);
   if(!existing.count(name))names.push_back(name);
  }
 }else for(int i=4;i<argc;i++)names.emplace_back(argv[i]);
 for(const auto &name:names){
  unsigned match=0;
  for(unsigned id=1;id<btf__type_cnt(base);id++){
   auto *type=btf__type_by_id(base,id);
   if(btf_is_func(type)&&name==btf__name_by_offset(base,type->name_off)){
    fprintf(stderr,"existing function: %s\n",name.c_str());return 4;
   }
  }
  for(unsigned id=1;id<btf__type_cnt(extra);id++){
   auto *type=btf__type_by_id(extra,id);
   if(btf_is_func(type)&&name==btf__name_by_offset(extra,type->name_off)){
    if(match){fprintf(stderr,"ambiguous function: %s\n",name.c_str());return 4;}match=id;
   }
  }
  if(!match){fprintf(stderr,"missing function: %s\n",name.c_str());return 4;}
  collect(match);
  printf("append_function=%s\n",name.c_str());
 }
 // Preserve tags on the function, its arguments and all referenced types.
 bool changed;
 do{
  changed=false;
  for(unsigned id=1;id<btf__type_cnt(extra);id++){
   auto *type=btf__type_by_id(extra,id);
   if(btf_is_decl_tag(type)&&closure.count(type->type)&&!closure.count(id)){
    collect(id);changed=true;
   }
  }
 }while(changed);
 if(!valid)return 5;
 unsigned rawSize;const void *baseRaw=btf__raw_data(base,&rawSize);
 btf *frozen=btf__new(baseRaw,rawSize);
 btf *added=btf__new_empty_split(frozen);
 if(libbpf_get_error(frozen)||libbpf_get_error(added))return 6;
 std::map<unsigned,unsigned> ids{{0,0}};unsigned first=btf__type_cnt(base);
 for(unsigned id:closure)ids[id]=first+ids.size()-1;
 for(unsigned id:closure)
  if(btf__add_type(added,extra,btf__type_by_id(extra,id))!=int(ids.at(id)))return 6;
 for(unsigned id:closure){
  auto *type=const_cast<btf_type*>(btf__type_by_id(added,ids.at(id)));
  if(!references(type,[&](unsigned &child){child=ids.at(child);}))return 6;
 }
 // Deduplicate against immutable base BTF, which preserves its IDs. Duplicated
 // common type names otherwise make existing nominal ABI lookups ambiguous.
 if(btf__dedup(added,nullptr))return 6;
 unsigned appended=btf__type_cnt(added)-first;
 for(unsigned id=first;id<btf__type_cnt(added);id++)
  if(btf__add_type(base,added,btf__type_by_id(added,id))!=int(id))return 6;
 unsigned size=0;const void *raw=btf__raw_data(base,&size);
 btf *check=btf__new(raw,size);if(libbpf_get_error(check))return 7;
 FILE *out=fopen(argv[3],"wb");if(!out||fwrite(raw,1,size,out)!=size||fclose(out))return 8;
 printf("retained_types=%u appended_types=%u functions=%zu\n",first-1,appended,names.size());
 btf__free(check);btf__free(added);btf__free(frozen);btf__free(extra);btf__free(base);return 0;
}

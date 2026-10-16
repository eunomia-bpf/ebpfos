// SPDX-License-Identifier: GPL-2.0-only
// Recover callback type identity from actual named source table fields.
#include "storage_relocations.h"
#include <filesystem>
#include <fstream>
#include <iostream>
using namespace ebpfos;
using namespace ebpfos::component_link;
struct Shape {
 unsigned padding=0,size=16,offset=0;
 bool alias=false,missingOwner=false,renameOwner=false,renameField=false;
 bool secondOwner=false,splitEndpoint=false,duplicateOwner=false,qualified=false;
 bool unionOwner=false;
 const char *parameter="object",*tag=nullptr,*decoyTag=nullptr;
};
struct Fixture {unsigned prototype=0,pointer=0,field=0;};
static Fixture fixture(const std::string &path,Shape s,bool native) {
 btf *types=btf__new_empty();if(libbpf_get_error(types))return {};
 for(unsigned i=0;i<s.padding;++i)btf__add_int(types,("padding"+std::to_string(i)).c_str(),1,0);
 int word=btf__add_int(types,"unsigned long",8,0);
 int payload=btf__add_struct(types,"payload",8);btf__add_field(types,"value",word,0,0);
 int argument=btf__add_ptr(types,payload);
 auto signature=[&](const char *parameter,bool qualified,const char *tag){
  int value=payload;
  if(tag)value=btf__add_type_tag(types,tag,value);
  if(qualified)value=btf__add_const(types,value);
  int a=(tag || qualified)?btf__add_ptr(types,value):argument;
  int proto=btf__add_func_proto(types,0);btf__add_func_param(types,parameter,a);
  int pointer=btf__add_ptr(types,proto),field=pointer;
  if(s.alias)field=btf__add_typedef(types,"callback_t",pointer);
  return Fixture{unsigned(proto),unsigned(pointer),unsigned(field)};
 };
 // The smallest equal IDs deliberately belong to implementations rather than
 // to the table field. Signature similarity cannot select the right copy.
 if(native)for(unsigned i=0;i<2;++i){auto f=signature(i?"other":"implementation",false,s.decoyTag);btf__add_func(types,("implementation"+std::to_string(i)).c_str(),BTF_FUNC_GLOBAL,f.prototype);}
 auto field=signature(s.parameter,s.qualified,s.tag);
 auto owner=[&](const char *name,Fixture value){
  int record=s.unionOwner?btf__add_union(types,name,s.size):btf__add_struct(types,name,s.size);
  btf__add_field(types,s.renameField?"different":"callback",value.field,s.offset,0);
  return record;
 };
 if(!s.missingOwner){owner(s.renameOwner?"other_ops":"ops",field);if(s.duplicateOwner)owner("ops",field);}
 if(s.secondOwner)owner("other_ops",s.splitEndpoint?signature("second",s.qualified,s.tag):field);
 __u32 bytes=0;auto *data=btf__raw_data(types,&bytes);std::ofstream out(path,std::ios::binary);out.write(static_cast<const char*>(data),bytes);out.close();btf__free(types);return out?field:Fixture{};
}
int main(int argc,char **argv){
 if(argc!=2)return 2;std::filesystem::create_directories(argv[1]);unsigned failed=0;
 std::cout<<"case,expected,observed,source_type,target_field_type,mapped_type,passed\n";
 auto check=[&](const char *name,Shape before,Shape after,bool expected,unsigned kind=0){
  std::string prefix=std::string(argv[1])+"/"+name;auto a=fixture(prefix+"-source.btf",before,false),b=fixture(prefix+"-native.btf",after,true);unsigned source=kind==0?a.prototype:kind==1?a.pointer:a.field,target=kind==0?b.prototype:kind==1?b.pointer:b.field,mapped=0;
  if(source&&target){BTF old((prefix+"-source.btf").c_str()),next((prefix+"-native.btf").c_str());int first=btf__add_btf(old.data,next.data);if(first>0){unsigned shift=first-1;for(auto &[id,tags]:next.storageDeclTags)old.storageDeclTags[id+shift]=tags;Relocations r(old,next,shift);mapped=r.type(source);}}
  bool observed=mapped==target,passed=source&&target&&observed==expected;failed+=!passed;std::cout<<name<<','<<expected<<','<<observed<<','<<source<<','<<target<<','<<mapped<<','<<passed<<'\n';
 };
 Shape original,native;native.padding=7;
 check("field_signature_not_first_equal_id",original,native,true);
 check("field_pointer_identity",original,native,true,1);
 auto sourceAlias=original,targetAlias=native;sourceAlias.alias=targetAlias.alias=true;
 check("typedef_callback_identity",sourceAlias,targetAlias,true,2);
 auto s=native;s.parameter="ordinary_label";check("ordinary_parameter_label",original,s,true);
 s=native;s.parameter="object__nullable";check("changed_argument_contract",original,s,false);
 auto sourceContract=original;sourceContract.parameter="object__nullable";s=native;s.parameter="object__nullable";check("preserved_argument_contract",sourceContract,s,true);
 check("removed_argument_contract",sourceContract,native,false);
 s=native;s.renameField=true;check("different_field",original,s,false);
 s=native;s.renameOwner=true;check("different_owner",original,s,false);
 s=native;s.missingOwner=true;check("missing_owner",original,s,false);
 auto noOwner=original;noOwner.missingOwner=true;check("unidentified_source_signature",noOwner,native,false);
 s=native;s.offset=64;check("changed_field_offset",original,s,false);
 s=native;s.size=24;check("changed_owner_layout",original,s,false);
 s=native;s.qualified=true;check("changed_argument_qualifier",original,s,false);
 s=native;s.tag="rcu";check("changed_argument_tag",original,s,false);
 auto tagged=original;tagged.tag=tagged.decoyTag="rcu";s=native;s.tag=s.decoyTag="rcu";check("preserved_argument_tag",tagged,s,true);
 auto pair=original;pair.secondOwner=true;s=native;s.secondOwner=true;check("consistent_owner_fields",pair,s,true);
 s.splitEndpoint=true;check("ambiguous_owner_endpoints",pair,s,false);
 s=native;s.duplicateOwner=true;check("ambiguous_owner_record",original,s,false);
 auto unionSource=original;unionSource.unionOwner=true;s=native;s.unionOwner=true;check("named_union_field",unionSource,s,true);
 return failed?1:0;
}

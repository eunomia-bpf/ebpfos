/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_CANDIDATE_H
#define RT_FUNCTION_CANDIDATE_H
// Shared by global named linking, task named linking and legacy component views.
// This only uses the existing authority loader and running-image BTF contracts.
struct RtFunctionCandidate {
 Loaded program;int native_id=-1,compiled_id=-1,result=-EINVAL;
 unsigned long long address=0;
};
static const char *rt_candidate_load_reason(int rc){
 return rc==-EMFILE||rc==-ENFILE||rc==-ENOMEM||rc==-ENOSPC?"runtime_refusal":"not_verified_current_image";
}
static RtFunctionCandidate rt_function_candidate(const llvm::json::Object &row,
 const btf *native,LoadContext context,const std::string &prefix){
 RtFunctionCandidate c;auto name=row.getString("function"),object=row.getString("object"),table=row.getString("fields");
 if(!name||!object||!table)return c;
 c.program=load(object->str().c_str(),name->str().c_str(),table->str().c_str(),prefix,16<<20,context);
 c.native_id=btf__find_by_name_kind(native,name->str().c_str(),BTF_KIND_FUNC);
 if(c.program.rc){c.result=c.program.rc;return c;}
 c.compiled_id=btf__find_by_name_kind(bpf_object__btf(c.program.object),name->str().c_str(),BTF_KIND_FUNC);
 c.address=c.compiled_id>0?target(c.program,c.compiled_id,prefix):0;
 c.result=c.native_id>0&&c.compiled_id>0&&c.address?0:-EPROTOTYPE;return c;
}
#endif

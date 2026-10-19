// Read-only matching census. No source transformation or verifier claim.
#include "../../../tools/componentizer/idioms/constant_table_loads.cpp"
#include "constant_array_fields.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char**argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m){d.print(argv[0],errs());return 1;}
 json::Array rows,unmatched;unsigned constants=0,matched=0;
 for(auto&f:*m)for(auto&i:instructions(f))if(auto*l=dyn_cast<LoadInst>(&i)) {
  auto*g=dyn_cast<GlobalVariable>(getUnderlyingObject(l->getPointerOperand()));
  if(!g||!g->isConstant()||ebpfos::isProgramStorage(*g))continue;
  ++constants;bool before=bool(table(*l,m->getDataLayout()));if(!before)before=bool(storageTable(*l,m->getDataLayout()));if(!before)before=bool(fieldTable(*l));
  auto after=ebpfos::constantArrayFieldRead(*l);bool supported=bool(after);
  if(after)for(auto*v:after->values){SmallPtrSet<Constant*,8> seen;if(l->getType()->isPointerTy()?!dataPointer(v,seen):!isa<ConstantInt>(v))supported=false;}
  if(before)++matched;else{auto*array=dyn_cast<ArrayType>(g->getValueType());auto*record=dyn_cast<StructType>(g->getValueType());unmatched.push_back(json::Object{{"function",f.getName().str()},{"global",g->getName().str()},{"array_elements",array?array->getNumElements():0},{"record",record?record->getName().str():""},{"ordered",l->isVolatile()||l->isAtomic()},{"definitive",g->hasDefinitiveInitializer()}});}
  if(supported&&!before){std::string text;raw_string_ostream s(text);l->print(s);rows.push_back(json::Object{{"function",f.getName().str()},{"global",g->getName().str()},{"cells",after->values.size()},{"load",s.str()}});}
 }
 outs()<<json::Value(json::Object{{"constant_loads",constants},{"existing_matches",matched},{"new_matches",std::move(rows)},{"unmatched",std::move(unmatched)},{"transformed",0}})<<'\n';
}

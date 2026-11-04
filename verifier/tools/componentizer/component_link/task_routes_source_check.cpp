static void compareSource(Module &old,Module &next,const Names &changes) {
 if(old.getTargetTriple()!=next.getTargetTriple()||old.getDataLayoutStr()!=next.getDataLayoutStr()||old.getPICLevel()!=next.getPICLevel()||old.getPIELevel()!=next.getPIELevel()||old.getCodeModel()!=next.getCodeModel()||old.getModuleInlineAsm()!=next.getModuleInlineAsm()||old.size()!=next.size()||old.global_size()!=next.global_size())throw std::runtime_error("source module shape changed");
 ValueToValueMapTy map;
 for(auto &global:next.globals()) {
  auto *original=old.getGlobalVariable(global.getName(),true);
  if(!original||!sameType(global.getValueType(),original->getValueType())||global.getLinkage()!=original->getLinkage()||global.isConstant()!=original->isConstant()||global.getAlign()!=original->getAlign()||global.getSection()!=original->getSection()||global.getThreadLocalMode()!=original->getThreadLocalMode())throw std::runtime_error("source storage changed");
  auto *a=ebpfos::native_set::nativeDataSource(global),*b=ebpfos::native_set::nativeDataSource(*original);
  std::set<std::pair<DIType *,DIType *>> seen;
  if(bool(a)!=bool(b)||(a&&!component_link::sameSourceType(a->getType(),b->getType(),seen)))throw std::runtime_error("source storage type changed");
  map[&global]=original;
 }
 for(auto &function:next) {
  auto *original=old.getFunction(function.getName());
  if(!original||!sameType(function.getFunctionType(),original->getFunctionType())||function.getCallingConv()!=original->getCallingConv()||function.getAttributes()!=original->getAttributes()||!component_link::sameUnitSourceTypes(function,*original))throw std::runtime_error("source function type changed");map[&function]=original;
 }
 for(auto &alias:next.aliases()){auto *original=old.getNamedAlias(alias.getName());if(!original||alias.getLinkage()!=original->getLinkage()||ebpfos::effects::source::codeConstant(alias.getAliasee())!=ebpfos::effects::source::codeConstant(original->getAliasee()))throw std::runtime_error("source alias changed");map[&alias]=original;}
 for(auto &global:next.globals()) {
  auto *original=old.getGlobalVariable(global.getName(),true);
  if(global.hasInitializer()!=original->hasInitializer() ||
     (global.hasInitializer()&&ebpfos::effects::source::codeConstant(global.getInitializer())!=ebpfos::effects::source::codeConstant(original->getInitializer())))throw std::runtime_error("source initializer changed");
 }
 // Both temporary copies reference the same original globals and callees.
 // No comparison copy is emitted as code or sent to a verifier.
 GlobalNumberState numbers;
 for(auto &function:next)if(!function.isDeclaration()&&!changes.count(function.getName().str())) {
  ValueToValueMapTy identity;auto *original=old.getFunction(function.getName());
  auto *left=copy(*original,old,identity,"comparison.old");auto *right=copy(function,old,map,"comparison.new");
  stripDebugInfo(*left);stripDebugInfo(*right);bool equal=FunctionComparator(left,right,&numbers).compare()==0;
  left->eraseFromParent();right->eraseFromParent();if(!equal)throw std::runtime_error("undeclared changed body: "+function.getName().str());
 }
}

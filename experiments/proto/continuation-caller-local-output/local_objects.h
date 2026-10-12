// SPDX-License-Identifier: GPL-2.0-only
// Lift fixed scalar local objects into the caller record before step cutting.
static unsigned liftLocalObjects(Module &m,Function &f) {
 SmallVector<AllocaInst*,4> objects;for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))objects.push_back(a);
 DominatorTree dom(f);LoopInfo loops(dom);
 unsigned words=0,id=0;for(auto *a:objects){auto *type=a->getAllocatedType();if(loops.getLoopFor(a->getParent())!=nullptr || !type->isIntegerTy() || type->getIntegerBitWidth()>64 || a->getArraySize()!=ConstantInt::get(a->getArraySize()->getType(),1) || a->getAlign()>Align(8))report_fatal_error("Prototype supports fixed scalar locals only");
  SmallVector<Instruction*,4> lifetime;for(auto *user:a->users())if(auto *intrinsic=dyn_cast<IntrinsicInst>(user);intrinsic && (intrinsic->getIntrinsicID()==Intrinsic::lifetime_start || intrinsic->getIntrinsicID()==Intrinsic::lifetime_end))lifetime.push_back(intrinsic);for(auto *i:lifetime)i->eraseFromParent();
  IRBuilder<> b(a);auto *address=b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),6+words,"source.local");a->replaceAllUsesWith(address);a->eraseFromParent();outs()<<"local_object,"<<id++<<","<<type->getIntegerBitWidth()<<","<<(6+words)*8<<"\n";words++;
 }
 outs()<<"local_words,"<<words<<"\n";return words;
}

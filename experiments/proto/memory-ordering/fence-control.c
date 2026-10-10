// SPDX-License-Identifier: GPL-2.0
// Compiler diagnostic only; no product fence lowering is proposed here.
void plain_fence(void){__atomic_thread_fence(__ATOMIC_SEQ_CST);}

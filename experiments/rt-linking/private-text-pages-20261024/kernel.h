/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X86_TEXT_PAGE_TEST_H
#define X86_TEXT_PAGE_TEST_H
struct mm_struct;
void text_page_test_release(struct mm_struct *mm);
int text_page_test_fork(struct mm_struct *mm, struct mm_struct *oldmm);
bool text_page_test_sync_path(struct mm_struct *mm, unsigned long address);
void text_page_test_sync_cpa(void);
#endif

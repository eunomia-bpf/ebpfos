/* SPDX-License-Identifier: GPL-2.0-only */
/* Host allocation fixture; no replacement kernel implementation. */
.data
.p2align 3
.globl assembly_pagewords
.type assembly_pagewords,@object
assembly_pagewords:
.quad 7,11
.size assembly_pagewords,.-assembly_pagewords
.globl assembly_short_words
.type assembly_short_words,@object
assembly_short_words:
.quad 3
.size assembly_short_words,.-assembly_short_words
.globl assembly_pointer_array
.type assembly_pointer_array,@object
assembly_pointer_array:
.quad 0,0
.size assembly_pointer_array,.-assembly_pointer_array
.globl assembly_unsized_words
.type assembly_unsized_words,@object
assembly_unsized_words:
.quad 13,17,19
.size assembly_unsized_words,.-assembly_unsized_words
.globl assembly_fraction_words
.type assembly_fraction_words,@object
assembly_fraction_words:
.quad 23
.byte 0
.size assembly_fraction_words,.-assembly_fraction_words
.globl assembly_zero_words
.type assembly_zero_words,@object
assembly_zero_words:
.size assembly_zero_words,0
.section .note.GNU-stack,"",@progbits

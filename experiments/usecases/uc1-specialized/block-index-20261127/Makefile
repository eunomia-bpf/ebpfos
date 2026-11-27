OUT ?= /workspaces/store/trees/edit-loop-native/inputs/workloads/block-index
CC ?= cc
CFLAGS := -O2 -g -std=gnu11 -Wall -Wextra -Werror -pthread
.PHONY: all
all: $(OUT)/btree-kv $(OUT)/btree.data
$(OUT)/btree-kv: lookup.c format.h
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) -static lookup.c -o $@
$(OUT)/btree.data: $(OUT)/btree-kv
	$< --create $@

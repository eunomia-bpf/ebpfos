CC ?= cc
OUT ?= /var/tmp/formal-examples
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror
.PHONY: all run
all: $(OUT)/plugin-v1.so $(OUT)/plugin-v2.so $(OUT)/plugin-host $(OUT)/rolling $(OUT)/object-host $(OUT)/retained-fields $(OUT)/control-progress $(OUT)/queued-messages $(OUT)/byte-fields $(OUT)/epoch-words $(OUT)/finite-records $(OUT)/inplace-records $(OUT)/native-graph $(OUT)/x86-publication $(OUT)/late-rules $(OUT)/late-graph
$(OUT):
	mkdir -p $@
$(OUT)/plugin-v1.so: plugin.c plugin.h | $(OUT)
	$(CC) $(CFLAGS) -fPIC -shared -DPLUGIN_VERSION=1 plugin.c -o $@
$(OUT)/plugin-v2.so: plugin.c plugin.h | $(OUT)
	$(CC) $(CFLAGS) -fPIC -shared -DPLUGIN_VERSION=2 plugin.c -o $@
$(OUT)/plugin-host: plugin_host.c plugin.h | $(OUT)
	$(CC) $(CFLAGS) plugin_host.c -o $@ -ldl -pthread
$(OUT)/rolling: rolling.c | $(OUT)
	$(CC) $(CFLAGS) rolling.c -o $@
$(OUT)/object-host: object_host.c | $(OUT)
	$(CC) $(CFLAGS) object_host.c -o $@ -pthread
$(OUT)/retained-fields: retained_fields.c | $(OUT)
	$(CC) $(CFLAGS) retained_fields.c -o $@ -pthread
$(OUT)/control-progress: control_progress.c | $(OUT)
	$(CC) $(CFLAGS) control_progress.c -o $@ -pthread
$(OUT)/queued-messages: queued_messages.c | $(OUT)
	$(CC) $(CFLAGS) queued_messages.c -o $@ -pthread
$(OUT)/byte-fields: byte_fields.c field_readers.c field_readers.h | $(OUT)
	$(CC) $(CFLAGS) byte_fields.c field_readers.c -o $@ -pthread
$(OUT)/epoch-words: epoch_words_example.c epoch_words.c epoch_words.h | $(OUT)
	$(CC) $(CFLAGS) epoch_words_example.c epoch_words.c -o $@
$(OUT)/finite-records: finite_records_example.c finite_records.c finite_records.h epoch_words.c epoch_words.h | $(OUT)
	$(CC) $(CFLAGS) finite_records_example.c finite_records.c epoch_words.c -o $@
$(OUT)/inplace-records: inplace_records_example.c inplace_records.c inplace_records.h | $(OUT)
	$(CC) $(CFLAGS) inplace_records_example.c inplace_records.c -o $@
$(OUT)/native-graph: native_graph_example.c native_graph.c native_graph.h | $(OUT)
	$(CC) $(CFLAGS) native_graph_example.c native_graph.c -o $@
$(OUT)/x86-publication: x86_publication.c | $(OUT)
	$(CC) $(CFLAGS) x86_publication.c -o $@ -pthread
$(OUT)/late-rules: late_rules.c | $(OUT)
	$(CC) $(CFLAGS) late_rules.c -o $@ -pthread
$(OUT)/late-graph: late_graph.c native_graph.c native_graph.h | $(OUT)
	$(CC) $(CFLAGS) late_graph.c native_graph.c -o $@ -pthread
run: all
	$(OUT)/plugin-host $(OUT)/plugin-v1.so $(OUT)/plugin-v2.so
	$(OUT)/rolling
	$(OUT)/object-host
	$(OUT)/retained-fields
	$(OUT)/control-progress
	$(OUT)/queued-messages
	$(OUT)/byte-fields
	$(OUT)/epoch-words
	$(OUT)/finite-records
	$(OUT)/inplace-records
	$(OUT)/native-graph
	$(OUT)/x86-publication
	$(OUT)/late-rules
	$(OUT)/late-graph

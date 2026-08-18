// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <errno.h>
#include <stdio.h>

#include "file_graph.h"

static void test_combined_alias(void)
{
	struct ebpfos_file_graph graph;
	const struct ebpfos_file_graph_slot *reader;
	const struct ebpfos_file_graph_slot *writer;

	assert(!ebpfos_file_graph_init_combined(&graph, 0, 7, 11, 22, 33));
	assert(ebpfos_file_graph_valid(&graph));
	reader = ebpfos_file_graph_select(&graph, false);
	writer = ebpfos_file_graph_select(&graph, true);
	assert(reader == writer);
	assert(reader->provider_id == 11);
	assert(reader->schema_hash == 22);
	assert(reader->provider_kind == 33);
	assert(reader->rights == (EBPFOS_FILE_GRAPH_RIGHT_READ |
				  EBPFOS_FILE_GRAPH_RIGHT_APPEND));
	assert(graph.publish_frontier == 7);
}

static void test_split_roles(void)
{
	const struct ebpfos_file_graph_slot reader = {
		.provider_id = 41,
		.schema_hash = 51,
		.provider_kind = 61,
		.rights = EBPFOS_FILE_GRAPH_RIGHT_READ,
	};
	const struct ebpfos_file_graph_slot writer = {
		.provider_id = 42,
		.schema_hash = 52,
		.provider_kind = 62,
		.rights = EBPFOS_FILE_GRAPH_RIGHT_APPEND,
	};
	struct ebpfos_file_graph graph;

	assert(!ebpfos_file_graph_init_split(&graph, 4, 9, &reader, &writer));
	assert(ebpfos_file_graph_valid(&graph));
	assert(ebpfos_file_graph_select(&graph, false)->provider_id == 41);
	assert(ebpfos_file_graph_select(&graph, true)->provider_id == 42);
	assert(ebpfos_file_graph_select(&graph, false) !=
	       ebpfos_file_graph_select(&graph, true));
	assert(graph.publish_frontier == 9);
}

static void test_invalid_graphs_fail_closed(void)
{
	struct ebpfos_file_graph_slot reader = {
		.provider_id = 71,
		.schema_hash = 81,
		.provider_kind = 91,
		.rights = EBPFOS_FILE_GRAPH_RIGHT_READ,
	};
	struct ebpfos_file_graph_slot writer = {
		.provider_id = 72,
		.schema_hash = 82,
		.provider_kind = 92,
		.rights = EBPFOS_FILE_GRAPH_RIGHT_APPEND,
	};
	struct ebpfos_file_graph graph;

	assert(ebpfos_file_graph_init_split(&graph, 0, 0, &reader, &writer) ==
	       -EINVAL);
	writer.provider_id = reader.provider_id;
	assert(ebpfos_file_graph_init_split(&graph, 1, 0, &reader, &writer) ==
	       -EINVAL);
	writer.provider_id = 72;
	reader.rights |= EBPFOS_FILE_GRAPH_RIGHT_APPEND;
	assert(ebpfos_file_graph_init_split(&graph, 1, 0, &reader, &writer) ==
	       -EINVAL);

	assert(!ebpfos_file_graph_init_combined(&graph, 1, 0, 73, 83, 93));
	graph.append_slot = 1;
	assert(!ebpfos_file_graph_valid(&graph));
	assert(!ebpfos_file_graph_select(&graph, false));
	assert(!ebpfos_file_graph_select(&graph, true));
}

int main(void)
{
	test_combined_alias();
	test_split_roles();
	test_invalid_graphs_fail_closed();
	puts("file-graph: PASS");
	return 0;
}

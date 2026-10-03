// SPDX-License-Identifier: GPL-2.0-only
/* Experiment-only test of drain wakeups, linked into the saved test variant. */
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/init.h>
#include <linux/kthread.h>
#include <linux/printk.h>
#include "component_graph.h"

struct drain_test {
	struct ebpfos_component_gate gate;
	struct completion done;
	int error;
};

static int drain_worker(void *data)
{
	struct drain_test *test = data;

	test->error = ebpfos_component_gate_engage(&test->gate);
	complete(&test->done);
	for (;;) {
		set_current_state(TASK_INTERRUPTIBLE);
		if (kthread_should_stop())
			break;
		schedule();
	}
	__set_current_state(TASK_RUNNING);
	return 0;
}

static int run_drain(bool abort)
{
	struct drain_test test;
	struct task_struct *worker;
	unsigned int i;
	bool waiting, finished;

	ebpfos_component_gate_init(&test.gate);
	init_completion(&test.done);
	test.error = -EINPROGRESS;
	ebpfos_component_gate_enter(&test.gate);
	worker = kthread_run(drain_worker, &test, "s-gate-drain");
	if (IS_ERR(worker)) {
		ebpfos_component_gate_exit(&test.gate);
		return PTR_ERR(worker);
	}
	for (i = 0; i < 1000 && !waitqueue_active(&test.gate.waitq); i++)
		msleep(1);
	waiting = READ_ONCE(test.gate.draining) &&
		waitqueue_active(&test.gate.waitq) && !completion_done(&test.done);
	if (abort) {
		ebpfos_component_gate_abort(&test.gate);
		/* Let the woken drainer recheck the still-acquired gate and sleep. */
		msleep(20);
		waiting &= !READ_ONCE(test.gate.draining) &&
			waitqueue_active(&test.gate.waitq) && !completion_done(&test.done);
	}
	ebpfos_component_gate_exit(&test.gate);
	finished = wait_for_completion_timeout(&test.done, HZ) != 0;
	if (!finished) {
		/* Clean up even when testing a candidate with a lost final wakeup. */
		wake_up_all(&test.gate.waitq);
		wait_for_completion(&test.done);
	}
	kthread_stop(worker);
	ebpfos_component_gate_abort(&test.gate);
	if (!waiting || !finished || test.error) {
		pr_err("S_GATE_DRAIN_FAIL abort=%d waiting=%d finished=%d error=%d\n",
		       abort, waiting, finished, test.error);
		return -EINVAL;
	}
	return 0;
}

static int __init gate_regression_init(void)
{
	unsigned int i;

	for (i = 0; i < 16; i++)
		if (run_drain(false) || run_drain(true))
			return -EINVAL;
	pr_info("S_GATE_DRAIN_PASS normal=16 aborted_pending=16\n");
	return 0;
}
late_initcall(gate_regression_init);

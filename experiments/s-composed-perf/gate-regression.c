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
	waiting = ebpfos_component_gate_is_draining(&test.gate) &&
		waitqueue_active(&test.gate.waitq) && !completion_done(&test.done);
	if (abort) {
		ebpfos_component_gate_abort(&test.gate);
		/* Let the woken drainer recheck the still-acquired gate and sleep. */
		msleep(20);
		waiting &= !ebpfos_component_gate_is_draining(&test.gate) &&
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

struct reader_test {
	struct ebpfos_component_gate gate;
	struct completion ready[4];
	atomic_t active;
	atomic_t mixed;
	unsigned long epoch;
	unsigned long calls[4];
};

struct reader_arg {
	struct reader_test *test;
	unsigned int cpu;
};

static int reader_worker(void *data)
{
	struct reader_arg *arg = data;
	struct reader_test *test = arg->test;
	unsigned long epoch;

	complete(&test->ready[arg->cpu]);
	while (!kthread_should_stop()) {
		if (ebpfos_component_gate_try_enter(&test->gate)) {
			epoch = READ_ONCE(test->epoch);
			atomic_inc(&test->active);
			udelay(1);
			if (epoch != READ_ONCE(test->epoch))
				atomic_inc(&test->mixed);
			atomic_dec(&test->active);
			test->calls[arg->cpu]++;
			ebpfos_component_gate_exit(&test->gate);
		}
		cond_resched();
	}
	return 0;
}

static int run_readers(void)
{
	struct reader_test test = {};
	struct reader_arg args[4];
	struct task_struct *workers[4] = {};
	unsigned int cpu, i;
	unsigned long calls = 0;
	int error = 0;

	ebpfos_component_gate_init(&test.gate);
	atomic_set(&test.active, 0);
	atomic_set(&test.mixed, 0);
	for (cpu = 0; cpu < 4; cpu++) {
		init_completion(&test.ready[cpu]);
		args[cpu].test = &test;
		args[cpu].cpu = cpu;
		workers[cpu] = kthread_create(reader_worker, &args[cpu],
					      "s-gate-reader/%u", cpu);
		if (IS_ERR(workers[cpu])) {
			error = PTR_ERR(workers[cpu]);
			workers[cpu] = NULL;
			goto stop;
		}
		kthread_bind(workers[cpu], cpu);
		wake_up_process(workers[cpu]);
		wait_for_completion(&test.ready[cpu]);
	}
	for (i = 0; i < 64; i++) {
		error = ebpfos_component_gate_engage(&test.gate);
		if (error)
			break;
		if (atomic_read(&test.active) ||
		    ebpfos_component_gate_try_enter(&test.gate) ||
		    ebpfos_component_gate_engage(&test.gate) != -EBUSY) {
			error = -EINVAL;
			break;
		}
		WRITE_ONCE(test.epoch, i + 1);
		ebpfos_component_gate_abort(&test.gate);
		msleep(1);
	}
stop:
	ebpfos_component_gate_abort(&test.gate);
	for (cpu = 0; cpu < 4; cpu++) {
		if (!workers[cpu])
			continue;
		kthread_stop(workers[cpu]);
		calls += test.calls[cpu];
		if (!test.calls[cpu])
			error = -EINVAL;
	}
	if (error || atomic_read(&test.active) || atomic_read(&test.mixed)) {
		pr_err("S_GATE_CONTENTION_FAIL error=%d active=%d mixed=%d calls=%lu\n",
		       error, atomic_read(&test.active), atomic_read(&test.mixed), calls);
		return -EINVAL;
	}
	pr_info("S_GATE_CONTENTION_PASS readers=4 drains=64 mixed=0 calls=%lu\n", calls);
	return 0;
}

static int __init gate_regression_init(void)
{
	unsigned int i;

	for (i = 0; i < 16; i++)
		if (run_drain(false) || run_drain(true))
			return -EINVAL;
	pr_info("S_GATE_DRAIN_PASS normal=16 aborted_pending=16\n");
	return run_readers();
}
late_initcall(gate_regression_init);

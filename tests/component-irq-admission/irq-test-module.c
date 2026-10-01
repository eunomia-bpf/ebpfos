// SPDX-License-Identifier: GPL-2.0-only
#include <linux/completion.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_irq_route.h>
#include <linux/errno.h>
#include <linux/hardirq.h>
#include <linux/hrtimer.h>
#include <linux/init.h>
#include <linux/jiffies.h>
#include <linux/module.h>

#define OBJECT 0x49525141444d4954ULL
#define ROLE 0x49525150524f5601ULL

static DECLARE_COMPLETION(done);
static struct hrtimer timer;
static u64 observed_epoch;
static u32 provider_id, provider_status;
static int route_error;
static bool hardirq_seen;
static bool expect_closed;
static unsigned long long expected_epoch = 1;
static unsigned int expected_status = 8;
module_param(expect_closed, bool, 0444);
module_param(expected_epoch, ullong, 0444);
module_param(expected_status, uint, 0444);

static enum hrtimer_restart run_route(struct hrtimer *unused)
{
	struct ebpfos_component_irq_frame frame = {
		.args = { 3, 5 },
	};

	hardirq_seen = in_hardirq();
	route_error = ebpfos_irq_route_call(OBJECT, ROLE, &frame,
		&observed_epoch, &provider_id, &provider_status);
	complete(&done);
	return HRTIMER_NORESTART;
}

static int __init irq_route_test_init(void)
{
	bool finished;

	hrtimer_setup(&timer, run_route, CLOCK_MONOTONIC, HRTIMER_MODE_REL);
	hrtimer_start(&timer, ms_to_ktime(1), HRTIMER_MODE_REL);
	finished = wait_for_completion_timeout(&done, 5 * HZ);
	hrtimer_cancel(&timer);
	if (!finished)
		return -ETIMEDOUT;
	if (expect_closed) {
		if (!hardirq_seen || route_error != -EAGAIN ||
		    observed_epoch || provider_id || provider_status) {
			pr_err("COMPONENT_IRQ_GATE_FAIL hardirq=%d error=%d epoch=%llu provider=%u status=%u\n",
			       hardirq_seen, route_error, observed_epoch,
			       provider_id, provider_status);
			return -EINVAL;
		}
		pr_info("COMPONENT_IRQ_GATE_PASS hardirq=1 error=%d\n",
			route_error);
		return 0;
	}
	if (!hardirq_seen || route_error ||
	    observed_epoch != expected_epoch || !provider_id ||
	    provider_status != expected_status) {
		pr_err("COMPONENT_IRQ_ROUTE_FAIL hardirq=%d error=%d epoch=%llu provider=%u status=%u\n",
		       hardirq_seen, route_error, observed_epoch, provider_id,
		       provider_status);
		return -EINVAL;
	}
	pr_info("COMPONENT_IRQ_ROUTE_PASS hardirq=1 epoch=%llu status=%u provider=%u\n",
		observed_epoch, provider_status, provider_id);
	return 0;
}
module_init(irq_route_test_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("eBPFOS IRQ route KVM test");

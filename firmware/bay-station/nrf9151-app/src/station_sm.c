#include "station_sm.h"

#include <errno.h>
#include <stddef.h>

void uwbrl_station_sm_init(struct uwbrl_station_sm *sm)
{
	*sm = (struct uwbrl_station_sm){ .state = UWBRL_ST_BOOT };
}

int uwbrl_station_sm_dispatch(struct uwbrl_station_sm *sm,
			      enum uwbrl_station_event event, int error)
{
	if (sm == NULL) {
		return -EINVAL;
	}

	enum uwbrl_station_state next = sm->state;
	switch (event) {
	case UWBRL_EV_START:
		if (sm->state != UWBRL_ST_BOOT) return -EALREADY;
		next = UWBRL_ST_SELF_TEST;
		break;
	case UWBRL_EV_SELF_TEST_OK:
		if (sm->state != UWBRL_ST_SELF_TEST) return -EINVAL;
		next = UWBRL_ST_WAIT_FOR_SYNC;
		break;
	case UWBRL_EV_SELF_TEST_PARTIAL:
		if (sm->state != UWBRL_ST_SELF_TEST) return -EINVAL;
		next = UWBRL_ST_DEGRADED;
		break;
	case UWBRL_EV_SELF_TEST_FATAL:
		if (sm->state != UWBRL_ST_SELF_TEST) return -EINVAL;
		next = UWBRL_ST_FAULT;
		break;
	case UWBRL_EV_SYNC_OK:
		if (sm->state != UWBRL_ST_WAIT_FOR_SYNC) return -EINVAL;
		next = UWBRL_ST_READY;
		break;
	case UWBRL_EV_SYNC_FAILED:
		if (sm->state != UWBRL_ST_WAIT_FOR_SYNC) return -EINVAL;
		next = UWBRL_ST_DEGRADED;
		break;
	case UWBRL_EV_RANGE_BEGIN:
		if (sm->state != UWBRL_ST_READY) return -EBUSY;
		next = UWBRL_ST_RANGING;
		break;
	case UWBRL_EV_RANGE_DONE:
		if (sm->state != UWBRL_ST_RANGING) return -EINVAL;
		next = UWBRL_ST_READY;
		break;
	case UWBRL_EV_RANGE_FAILED:
		if (sm->state != UWBRL_ST_RANGING) return -EINVAL;
		next = UWBRL_ST_DEGRADED;
		break;
	case UWBRL_EV_RECOVERY_OK:
		if (sm->state != UWBRL_ST_DEGRADED && sm->state != UWBRL_ST_FAULT) return -EINVAL;
		next = UWBRL_ST_SELF_TEST;
		break;
	case UWBRL_EV_SHUTDOWN:
		next = UWBRL_ST_FAULT;
		break;
	default:
		return -EINVAL;
	}

	if (next != sm->state) {
		sm->state = next;
		sm->transition_count++;
	}
	sm->last_error = error;
	return 0;
}

const char *uwbrl_station_state_name(enum uwbrl_station_state state)
{
	static const char *const names[] = {
		[UWBRL_ST_BOOT] = "boot",
		[UWBRL_ST_SELF_TEST] = "self-test",
		[UWBRL_ST_WAIT_FOR_SYNC] = "wait-for-sync",
		[UWBRL_ST_READY] = "ready",
		[UWBRL_ST_RANGING] = "ranging",
		[UWBRL_ST_DEGRADED] = "degraded",
		[UWBRL_ST_FAULT] = "fault",
	};
	return state < sizeof(names) / sizeof(names[0]) && names[state] != NULL ? names[state] : "invalid";
}

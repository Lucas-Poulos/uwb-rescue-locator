#ifndef UWBRL_STATION_SM_H_
#define UWBRL_STATION_SM_H_

#include <stdbool.h>
#include <stdint.h>

/* Event-driven lifecycle for the fixed station. A0 remains the ranging
 * initiator; this lifecycle does not model the four anchors as peers. */
enum uwbrl_station_state {
	UWBRL_ST_BOOT = 0,
	UWBRL_ST_SELF_TEST,
	UWBRL_ST_WAIT_FOR_SYNC,
	UWBRL_ST_READY,
	UWBRL_ST_RANGING,
	UWBRL_ST_DEGRADED,
	UWBRL_ST_FAULT,
};

enum uwbrl_station_event {
	UWBRL_EV_START = 0,
	UWBRL_EV_SELF_TEST_OK,
	UWBRL_EV_SELF_TEST_PARTIAL,
	UWBRL_EV_SELF_TEST_FATAL,
	UWBRL_EV_SYNC_OK,
	UWBRL_EV_SYNC_FAILED,
	UWBRL_EV_RANGE_BEGIN,
	UWBRL_EV_RANGE_DONE,
	UWBRL_EV_RANGE_FAILED,
	UWBRL_EV_RECOVERY_OK,
	UWBRL_EV_SHUTDOWN,
};

struct uwbrl_station_sm {
	enum uwbrl_station_state state;
	uint32_t transition_count;
	int last_error;
};

void uwbrl_station_sm_init(struct uwbrl_station_sm *sm);
int uwbrl_station_sm_dispatch(struct uwbrl_station_sm *sm,
			      enum uwbrl_station_event event, int error);
const char *uwbrl_station_state_name(enum uwbrl_station_state state);

#endif

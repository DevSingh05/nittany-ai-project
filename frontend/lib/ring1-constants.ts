// Numbers the browser copies from the backend rules so it works offline. backend/tests/test_ring1.py
// reads this file and fails if any value drifts from the rules code.

// backend/app/rules/base.py WORK_HOURS_PER_MONTH, and medicaid.py INCOME_THRESHOLD (80 x $7.25).
export const WORK_HOURS_PER_MONTH = 80;
export const INCOME_THRESHOLD = 580;

// backend/app/rules/medicaid.py and snap.py NOTICE_RESPONSE_DAYS, snap.py SNAP_FAIR_HEARING_DAYS.
export const MEDICAID_NOTICE_RESPONSE_DAYS = 30;
export const SNAP_NOTICE_RESPONSE_DAYS = 10;
export const SNAP_FAIR_HEARING_DAYS = 90;

// backend/app/services/rollup.py: credit hours x 3 x 4.33 (see NOTES in medicaid.py).
export const SCHOOL_HOURS_PER_CREDIT = 3;
export const WEEKS_PER_MONTH = 4.33;

// backend/app/services/reminders.py: alarms this many days before each date.
export const ALARM_DAYS_BEFORE = [30, 14, 7, 1] as const;

// Contacts, from backend/app/services/packet.py (checked Dec 10, 2026).
export const COMPASS_URL = "www.compass.state.pa.us";
export const SCSC_PHONE = "1-877-395-8930";
export const SCSC_PHILLY = "215-560-7226";

// Citation for the two ways to meet the rule (42 CFR 435.552), as in rules/medicaid.py.
export const CFR_552 = "https://www.ecfr.gov/current/title-42/section-435.552";

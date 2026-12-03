"""
Shared settings for every network.

All thresholds used in the paper are defined here, so a reader can see (and change)
them in one place.
"""

# The 17 durations examined, in hours
DURATIONS = [1, 2, 3, 4, 5, 6, 9, 12, 15, 18, 24, 30, 36, 42, 48, 60, 72]

# A duration total only counts if at least this share of its hours have valid data
# (for a 24-hour total, 18 hours must be present)
COMPLETENESS = 0.75

# Isolated hours above this value (inches) with no rain in the hour before and after
# are treated as gauge errors and removed
MAX_ISOLATED_HOURLY = 3.0

# Trace (T) reports are set to this value (inches)
TRACE_VALUE = 0.001

# Number of hours before each window checked for missing data
PRIOR_HOURS_CHECK = 6

# Number of separate (non-overlapping) events kept per station and duration (ASOS)
EVENTS_PER_STATION = 3

# Hours that must separate two events at the same station for them to count as
# separate storms
EVENT_SEPARATION_HOURS = 24

# Number of values per duration kept in the ranked summary files
TOP_N = 15

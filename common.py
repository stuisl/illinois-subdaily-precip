"""Helpers shared by the ICN and ASOS pipelines."""
import math

import numpy as np
import pandas as pd

import settings


def screen_spikes(hourly):
    """
    Remove isolated hours above MAX_ISOLATED_HOURLY with no rain in the hour before
    and after. A missing neighbor is treated as no rain. Returns the screened series
    and the number of hours removed.
    """
    before = hourly.shift(1).fillna(0)
    after = hourly.shift(-1).fillna(0)
    spike = (hourly > settings.MAX_ISOLATED_HOURLY) & (before == 0) & (after == 0)
    return hourly.mask(spike), int(spike.sum())


def min_hours(duration):
    """Smallest number of valid hours a window of this duration needs."""
    return max(1, math.ceil(duration * settings.COMPLETENESS))


def top_events(hourly, station, n_events=1):
    """
    Find the largest total for every duration in an hourly series.
    Missing hours stay missing (NaN): they are never counted as zero rain, and a window
    only counts if it meets the completeness rule. When n_events > 1, each later event must
    start at least EVENT_SEPARATION_HOURS after (or end that long before) an earlier one,
    so each one is a separate storm.

    Each result also records how many hours are missing inside the window and in the
    PRIOR_HOURS_CHECK hours before it, for the "sufficient data before the reading" check.
    """
    results = []
    has_data = hourly.notna().astype(int)
    k = settings.PRIOR_HOURS_CHECK
    for dur in settings.DURATIONS:
        roll = hourly.rolling(window=dur, min_periods=min_hours(dur)).sum()
        count = has_data.rolling(window=dur, min_periods=1).sum()
        remaining = roll.copy()

        for rank in range(1, n_events + 1):
            if remaining.notna().sum() == 0 or remaining.max() < 0.01:
                break
            end = remaining.idxmax()
            total = float(remaining.max())
            start = end - pd.Timedelta(hours=dur - 1)

            missing_in_window = int(dur - count.loc[end])
            prior = hourly.loc[start - pd.Timedelta(hours=k): start - pd.Timedelta(hours=1)]
            missing_prior = int(k - prior.notna().sum())

            if missing_prior > 0:
                flag = "CHECK: missing data before window"
            elif missing_in_window > 0:
                flag = "CHECK: missing hours inside window"
            else:
                flag = "OK"

            results.append({
                "Station": station,
                "Duration_hrs": dur,
                "Event_rank_at_station": rank,
                "Max_Precip_in": round(total, 2),
                "Start_hour_ending": start,
                "End_hour_ending": end,
                "Missing_hours_in_window": missing_in_window,
                f"Missing_hours_prior_{k}h": missing_prior,
                "Data_flag": flag,
            })

            # Block out every window that overlaps this one or falls within
            # EVENT_SEPARATION_HOURS of it, so the next event is a separate storm
            gap = pd.Timedelta(hours=settings.EVENT_SEPARATION_HOURS)
            remaining.loc[start - gap: end + gap + pd.Timedelta(hours=dur - 1)] = np.nan
    return results


def rank_by_duration(events, value_col="Max_Precip_in", n=None):
    """Keep the top n values for each duration across all stations, with a Rank column."""
    n = n or settings.TOP_N
    ranked = (events.sort_values(["Duration_hrs", value_col], ascending=[True, False])
              .groupby("Duration_hrs").head(n).copy())
    ranked.insert(1, "Rank", ranked.groupby("Duration_hrs").cumcount() + 1)
    return ranked

"""
Summarize-Records (ICN)
Reads all station results and identifies the highest values for each duration.
"""
import pandas as pd

from common import rank_by_duration


def summarize(all_results):
    results = pd.DataFrame(all_results)
    return results, rank_by_duration(results)

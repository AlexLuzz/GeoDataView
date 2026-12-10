import pandas as pd
import panel as pn

from geodataview.dashboards.dashboard_tools import *


def quantity_and_weather(dfs: dict[str, pd.DataFrame], weather: pd.DataFrame | None = None,
                         title: str = "Hydro"):
    """Top: the time series of the quantity chosen in a menu. Bottom: the weather."""
    all_dfs = list(dfs.values()) + ([weather] if weather is not None else [])
    filters = filter_widgets(all_dfs)
    quantity = pn.widgets.Select(name="quantity", options=list(dfs))
    filters = {"quantity": quantity, **filters}   # first in the dict, so first in the panel

    def chosen_quantity(**selection):
        df = select(dfs[selection["quantity"]], selection)
        return time_series(df, ylabel=selection["quantity"])

    grid = pn.GridSpec(sizing_mode="stretch_both", min_height=800)
    grid[0:3, 0] = pn.panel(pn.bind(chosen_quantity, **filters), sizing_mode="stretch_both")
    if weather is not None:
        grid[3, 0] = live_plot(weather_plot, [weather], filters) 
    show(filters, grid, title=title)


def one_row_per_quantity(dfs: dict[str, pd.DataFrame], weather: pd.DataFrame | None = None,
                         title: str = "Hydro"):
    """One row per DataFrame of dfs, then the weather at the bottom."""
    all_dfs = list(dfs.values()) + ([weather] if weather is not None else [])
    filters = filter_widgets(all_dfs)

    grid = pn.GridSpec(sizing_mode="stretch_both", min_height=300 * len(all_dfs))
    for row, (name, df) in enumerate(dfs.items()):
        grid[row, 0] = live_plot(time_series, [df], filters, ylabel=name)
    if weather is not None:
        grid[len(dfs), 0] = live_plot(weather_plot, [weather], filters)  
    show(filters, grid, title=title)


def retention(vwc: pd.DataFrame, suction: pd.DataFrame, title: str = "Retention curves"):
    """VWC against suction (log scale) for the sensors at the same depth, filtered by station,
    layer, depth... and time window."""
    filters = filter_widgets([vwc, suction])

    grid = pn.GridSpec(sizing_mode="stretch_both", min_height=800)
    grid[0, 0] = live_plot(retention_curves, [vwc, suction], filters)
    show(filters, grid, title=title)
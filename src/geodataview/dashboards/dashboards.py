import pandas as pd
import panel as pn

from geodataview.dashboards.dashboard_tools import *
from geodataview.dashboards.legend_tools import *


def quantity_and_weather(dfs: dict[str, pd.DataFrame], weather: pd.DataFrame | None = None,
                         stations_metadata: dict | None = None, positions: dict | None = None,
                         title: str = "Hydro"):
    """Left: the quantity chosen in a menu (top) and the weather (bottom).
    Right column: the soil profile with the displayed sensors (top) and the station map (bottom).

    stations_metadata: hydro.metadata["stations"] (layers); positions: the station positions file.
    Without them, the right column is not drawn.
    """
    all_dfs = list(dfs.values()) + ([weather] if weather is not None else [])
    filters = filter_widgets(all_dfs)
    quantity = pn.widgets.Select(name="quantity", options=list(dfs))
    filters = {"quantity": quantity, **filters}   # first in the dict, so first in the panel

    # Each cell is a function of the widget values; cell() links it to the widgets.
    def cell(function):
        return pn.panel(pn.bind(function, **filters), sizing_mode="stretch_both")

    def chosen(selection):
        """The DataFrame chosen in the menu, filtered."""
        return select(dfs[selection["quantity"]], selection)

    def quantity_plot(**selection):
        df = chosen(selection)
        if df.empty:
            return pn.pane.Markdown("Nothing to plot for this selection.")
        return time_series(df, ylabel=selection["quantity"], xlim=selection["time"],
                           xaxis=None, show_legend=False)

    def weather_row(**selection):
        return weather_plot(select(weather, selection), xlim=selection["time"])

    def profile_plot(**selection):
        df = chosen(selection)
        return profile(df, stations_metadata) if not df.empty else pn.pane.Markdown("")

    def map_plot(**selection):
        df = chosen(selection)
        return station_map(df, positions) if not df.empty else pn.pane.Markdown("")

    # 5 columns: 4 for the time plots (80 %), 1 for the profile and the map (20 %).
    grid = pn.GridSpec(sizing_mode="stretch_both")
    grid[0:3, 0:4] = cell(quantity_plot)
    if weather is not None:
        grid[3, 0:4] = cell(weather_row)
    if stations_metadata is not None:
        grid[0:3, 4] = cell(profile_plot)
    if positions is not None:
        grid[3, 4] = cell(map_plot)
    show(filters, grid, title=title)


def one_row_per_quantity(dfs: dict[str, pd.DataFrame], weather: pd.DataFrame | None = None,
                         title: str = "Hydro"):
    """One row per DataFrame of dfs, then the weather at the bottom."""
    all_dfs = list(dfs.values()) + ([weather] if weather is not None else [])
    filters = filter_widgets(all_dfs)

    grid = pn.GridSpec(sizing_mode="stretch_both")
    for row, (name, df) in enumerate(dfs.items()):
        grid[row, 0] = live_plot(time_series, [df], filters, ylabel=name)
    if weather is not None:
        grid[len(dfs), 0] = live_plot(weather_plot, [weather], filters)  
    show(filters, grid, title=title)


def retention(vwc: pd.DataFrame, suction: pd.DataFrame, title: str = "Retention curves"):
    """VWC against suction (log scale) for the sensors at the same depth, filtered by station,
    layer, depth... and time window."""
    filters = filter_widgets([vwc, suction])

    grid = pn.GridSpec(sizing_mode="stretch_both")
    grid[0, 0] = live_plot(retention_curves, [vwc, suction], filters)
    show(filters, grid, title=title)
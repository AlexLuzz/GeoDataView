"""Interactive dashboard of hydro time series (Panel + HoloViews), built from small blocks.

    filters = filter_widgets([vwc, suction])            # one widget per column level + time window
    grid = pn.GridSpec(sizing_mode="stretch_both")       # same idea as matplotlib's gridspec
    grid[0, 0:2] = live_plot(time_series, [vwc], filters, ylabel="VWC (m3/m3)")
    grid[1, 0:2] = live_plot(time_series, [suction], filters, ylabel="Suction (kPa)", logy=True)
    grid[:, 2] = live_plot(retention_curves, [vwc, suction], filters)
    show(filters, grid, title="Hydro 1A")

- filter_widgets: one widget per column level of the DataFrames (station, sensor_type, layer...),
  plus a time window. Shared by every plot.
- select: applies the widget values to one DataFrame.
- live_plot: a grid cell that redraws plot_function(*selected DataFrames) when a widget changes.
- Plot functions (time_series, retention_curves): DataFrames in, HoloViews plot out. To add a new
  kind of plot, write one more function like them; nothing else changes.

Resample the DataFrames before (in the main), e.g. vwc.resample("1D").mean(): fewer points, faster plots.
In the browser: click a legend entry to hide its curve. In the terminal: Ctrl+C stops the server.
"""

import colorcet as cc
import holoviews as hv
import pandas as pd
import panel as pn

pn.extension()          # loads the Panel widgets
hv.extension("bokeh")   # HoloViews draws with bokeh (interactive plots in the browser)

COLORS = cc.glasbey_dark  # 256 distinct colors, so neighbour sensors differ


# --- Filters --------------------------------------------------------------------------------------

def filter_widgets(dfs: list[pd.DataFrame]) -> dict:
    """One widget per column level found in the DataFrames, with every value selected, and a time
    window. Keys: the level names ("station", "sensor_type", "layer"...) and "time"."""
    # Values of each column level, e.g. "station" -> {"1A_PL_S2", "1A_PL_S1"}
    values = {}
    for df in dfs:
        for level in df.columns.names:
            if level is None or level == "depth_cm":  # plain columns (weather...), or no widget wanted
                continue
            if level not in values:
                values[level] = set()
            values[level].update(df.columns.get_level_values(level))

    widgets = {}
    for level in values:
        options = sorted(values[level])
        if level == "station":
            selected = options[:1]   # one station at launch, the plot stays light
        else:
            selected = options
        widgets[level] = pn.widgets.MultiChoice(name=level, options=options, value=selected)

    start = min(df.index.min() for df in dfs).to_pydatetime()
    end = max(df.index.max() for df in dfs).to_pydatetime()
    widgets["time"] = pn.widgets.DateRangeSlider(name="time", start=start, end=end, value=(start, end))
    return widgets


def select(df: pd.DataFrame, selection: dict) -> pd.DataFrame:
    """Rows of the time window, and columns whose level values are selected.
    selection: the widget values, e.g. {"station": ["1A_PL_S2"], ..., "time": (start, end)}."""
    start, end = selection["time"]
    df = df.sort_index().loc[start:end]
    for level, chosen in selection.items():
        if level in df.columns.names:  # a level this DataFrame doesn't have is ignored
            df = df.loc[:, df.columns.get_level_values(level).isin(chosen)]
    return df


def live_plot(plot_function, dfs: list[pd.DataFrame], filters: dict, **plot_options):
    """Grid cell showing plot_function(*selected dfs, **plot_options), redrawn when a filter changes."""
    def redraw(**selection):
        selected = [select(df, selection) for df in dfs]
        if any(df.empty for df in selected):
            return pn.pane.Markdown("Nothing to plot for this selection.")
        return plot_function(*selected, **plot_options)

    # pn.bind calls redraw with the current widget values (keyword = widget key), and again each
    # time a widget changes.
    return pn.panel(pn.bind(redraw, **filters), sizing_mode="stretch_both")


def show(filters: dict, grid, title: str = "Dashboard"):
    """Filters on the left, grid on the right; opens a browser tab."""
    controls = pn.Column(*filters.values(), width=250, scroll=True, sizing_mode="stretch_height")
    pn.Row(controls, grid, sizing_mode="stretch_both").show(title=title)


# --- Plot functions: DataFrames in, HoloViews plot out --------------------------------------------

def sensor_label(column) -> str:
    """("1A_PL_S2", "CS616", 28, "profile", "uncompacted_overburden") -> "1A_PL_S2 CS616 28 cm"."""
    if not isinstance(column, tuple):  # plain column name (weather...)
        return str(column)
    station, sensor_type, depth, location, layer = column
    label = f"{station} {sensor_type} {depth} cm"
    if location == "lysimeter":
        label += " lysimeter"
    return label


def time_series(df: pd.DataFrame, ylabel: str = "value", **options) -> hv.Overlay:
    """One curve per column against time. ylabel also names the y axis, so only plots with the
    same ylabel share their y range; all of them share the time axis."""
    curves = []
    for i, column in enumerate(df.columns):
        curve = hv.Curve((df.index, df[column]), "time", ylabel, label=sensor_label(column))
        curves.append(curve.opts(color=COLORS[i % len(COLORS)], tools=["hover"]))
    return hv.Overlay(curves).opts(responsive=True, show_grid=True, legend_position="top_left",
                                   click_policy="hide",
                                   backend_opts={"plot.min_border_right": 80},  # room of the weather plot's right axis
                                   **options)


def retention_curves(vwc: pd.DataFrame, suction: pd.DataFrame, **options) -> hv.Overlay:
    """VWC against suction (log scale), one cloud of points per CS229 with a VWC sensor at the same
    station, depth and location. Each point is one timestamp of the selected time window."""
    clouds = []
    for suction_column in suction.columns:
        station, _, depth, location, _ = suction_column
        for vwc_column in vwc.columns:
            if (vwc_column[0], vwc_column[2], vwc_column[3]) != (station, depth, location):
                continue
            points = pd.DataFrame({"suction": suction[suction_column], "vwc": vwc[vwc_column]}).dropna()
            label = f"{sensor_label(vwc_column)} / CS229"
            cloud = hv.Scatter(points, "suction", "vwc", label=label)
            clouds.append(cloud.opts(color=COLORS[len(clouds) % len(COLORS)], size=4, tools=["hover"]))

    if not clouds:
        return pn.pane.Markdown("No VWC sensor at the depth of a CS229 in this selection.")
    return hv.Overlay(clouds).opts(logx=True, xlabel="Suction (kPa)", ylabel="VWC (m3/m3)",
                                   responsive=True, show_grid=True, legend_position="right",
                                   click_policy="hide", **options)

def bars(df: pd.DataFrame, **options) -> hv.Overlay:
    """One series of vertical bars per column against time (rain...)."""
    bars = [hv.Bars((df.index, df[column]), "time", "value", label=str(column)) for column in df.columns]
    return hv.Overlay(bars).opts(responsive=True, show_grid=True, **options)

def weather_plot(weather: pd.DataFrame, precipitation: str = "Precipitation",
                 temperature: str = "Temperature", **options) -> hv.Overlay:
    """Daily precipitation as bars (left axis) and air temperature as a curve (right axis).
    precipitation, temperature: column names in the weather DataFrame."""
    bars = hv.Spikes((weather.index, weather[precipitation]), "time", "Precipitation (mm)")
    curve = hv.Curve((weather.index, weather[temperature]), "time", "Air temperature (degC)")
    return (bars.opts(color="steelblue", line_width=3) * curve.opts(color="firebrick", tools=["hover"])).opts(
        multi_y=True, responsive=True, show_grid=True,
        backend_opts={"plot.min_border_right": 80},
        **options)
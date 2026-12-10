"""Interactive dashboard of hydro time series (Panel + HoloViews).

    hydro_dashboard({"VWC (m3/m3)": vwc, "Suction (kPa)": suction}).show()

dfs: {name shown in the menu: df}. Each dataframe: index "time", columns
(station, type, depth_cm, location), as returned by HydroData. Add an entry in the main to see a
new quantity; nothing changes here.

In the browser: click a legend entry to hide its curve. In the terminal: Ctrl+C stops the server.
"""

import colorcet as cc
import holoviews as hv
import pandas as pd
import panel as pn


def hydro_dashboard(dfs: dict[str, pd.DataFrame]) -> pn.Row:
    pn.extension()          # loads the Panel widgets
    hv.extension("bokeh")   # HoloViews draws with bokeh (interactive plots in the browser)

    # 1. Menu content, read from the dfs: every station, every sensor type, the full period.
    dfs = {name: df for name, df in dfs.items() if not df.empty}  # e.g. no calibration
    station_names, layers, sensor_types, starts, ends = set(), set(), set(), [], []
    for table in dfs.values():
        station_names.update(table.columns.get_level_values("station"))
        layers.update(table.columns.get_level_values("layer"))
        sensor_types.update(table.columns.get_level_values("sensor_type"))
        starts.append(table.index.min())
        ends.append(table.index.max())
    station_names, layers, sensor_types = sorted(station_names), sorted(layers), sorted(sensor_types)
    start, end = min(starts).to_pydatetime(), max(ends).to_pydatetime()

    # 2. Widgets. Their .value is what the user has selected.
    variable_widget = pn.widgets.Select(name="Quantity", options=list(dfs))
    stations_widget = pn.widgets.MultiChoice(name="Stations", options=station_names, value=station_names[:1])
    layers_widget = pn.widgets.MultiChoice(name="Layers", options=layers, value=layers[:1])
    types_widget = pn.widgets.MultiChoice(name="Sensor types", options=sensor_types, value=sensor_types)
    time_window_widget = pn.widgets.DateRangeSlider(name="Time window", start=start, end=end, value=(start, end))
    rule = pn.widgets.Select(name="Resample (mean)", value=None,  # fewer points: a faster plot
                             options={"none": None, "6 hours": "6h", "1 day": "1D", "1 week": "1W"})

    # 3. The plot. Called again with the widget values each time a widget changes (see pn.bind below).
    def plot(variable, stations, layers, types, window, rule):
        df = dfs[variable]

        # Keep the columns of the selected stations and types, and the rows of the time window.
        station_ok = df.columns.get_level_values("station").isin(stations)
        layer_ok = df.columns.get_level_values("layer").isin(layers)
        type_ok = df.columns.get_level_values("sensor_type").isin(types)
        df = df.loc[window[0]:window[1], station_ok & layer_ok & type_ok]
        if rule is not None:
            df = df.resample(rule).mean()
        if df.empty:
            return pn.pane.Markdown("Nothing to plot for this selection.")

        # One curve per sensor; glasbey colors are all distinct, so neighbour sensors differ.
        curves = []
        for i, (station, sensor_type, depth, location, layer) in enumerate(df.columns):
            label = f"{station} {sensor_type} {depth} cm"
            if location == "lysimeter":
                label += " lysimeter"
            values = df[(station, sensor_type, depth, location, layer)]
            curve = hv.Curve((df.index, values), "time", "value", label=label)
            curves.append(curve.opts(color=cc.glasbey_dark[i % 256], tools=["hover"]))

        # Overlay: all curves on the same axes. click_policy="hide": a legend click hides a curve.
        return hv.Overlay(curves).opts(ylabel=variable, responsive=True, height=650, show_grid=True,
                                       legend_position="right", click_policy="hide")

    # 4. Layout: widgets on the left, plot on the right. pn.bind links the widgets to plot().
    controls = pn.Column(variable_widget, stations_widget, layers_widget, types_widget, time_window_widget, rule, width=320)
    figure = pn.panel(pn.bind(plot, variable_widget, stations_widget, layers_widget, types_widget, time_window_widget, rule), sizing_mode="stretch_width")
    return pn.Row(controls, figure, sizing_mode="stretch_width")
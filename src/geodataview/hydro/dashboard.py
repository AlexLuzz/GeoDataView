"""Interactive dashboard of hydro time series (Panel + HoloViews).

    hydro_dashboard({"VWC (m3/m3)": vwc, "Suction (kPa)": suction}).show()

Each table: index "time", columns (station, type, depth_cm, location). Click a legend entry to
hide its curve; Ctrl+C in the terminal stops the server.
"""

import colorcet as cc
import holoviews as hv
import pandas as pd
import panel as pn


def hydro_dashboard(tables: dict[str, pd.DataFrame]) -> pn.Row:
    pn.extension()
    hv.extension("bokeh")

    tables = {name: table for name, table in tables.items() if not table.empty}
    columns = pd.concat(tables.values(), axis=1).columns
    station_names = sorted(columns.unique("station"))
    sensor_types = sorted(columns.unique("type"))
    start = min(table.index.min() for table in tables.values()).to_pydatetime()
    end = max(table.index.max() for table in tables.values()).to_pydatetime()

    quantity = pn.widgets.Select(name="Quantity", options=list(tables))
    stations = pn.widgets.MultiChoice(name="Stations", options=station_names, value=station_names[:1])
    types = pn.widgets.MultiChoice(name="Sensor types", options=sensor_types, value=sensor_types)
    window = pn.widgets.DateRangeSlider(name="Time window", start=start, end=end, value=(start, end))
    rule = pn.widgets.Select(name="Resample (mean)", value="1D",
                             options={"none": None, "6 hours": "6h", "1 day": "1D", "1 week": "1W"})

    def plot(quantity, stations, types, window, rule):
        table = tables[quantity]
        keep = (table.columns.get_level_values("station").isin(stations)
                & table.columns.get_level_values("type").isin(types))
        table = table.loc[window[0]:window[1], keep]
        if rule:
            table = table.resample(rule).mean()
        if table.empty:
            return pn.pane.Markdown("Nothing to plot for this selection.")

        curves = []
        for i, (station, sensor_type, depth, location) in enumerate(table.columns):
            label = f"{station} {sensor_type} {depth} cm" + (" lysimeter" if location == "lysimeter" else "")
            values = table[(station, sensor_type, depth, location)].to_numpy()
            curve = hv.Curve((table.index, values), "time", "value", label=label)
            curves.append(curve.opts(color=cc.glasbey_dark[i % 256], tools=["hover"]))  # distinct colors

        return hv.Overlay(curves).opts(ylabel=quantity, responsive=True, height=650, show_grid=True,
                                       legend_position="right", click_policy="hide")

    controls = pn.Column(quantity, stations, types, window, rule, width=320)
    figure = pn.panel(pn.bind(plot, quantity, stations, types, window, rule), sizing_mode="stretch_width")
    return pn.Row(controls, figure, sizing_mode="stretch_width")
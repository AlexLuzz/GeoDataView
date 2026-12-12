import holoviews as hv
import pandas as pd

from geodataview.dashboards.dashboard_tools import COLORS, sensor_label

LAYER_COLORS = {
    "topsoil": "#8fe26e",
    "uncompacted_overburden": "#d9c6a3",
    "compacted_overburden": "#bfa68f",
    "plateau_rock": "#808080",
    "slope_rock": "#808080",
    "tailings": "#996969",
}


def profile(df: pd.DataFrame, stations_metadata: dict, **options) -> hv.Overlay:
    """Soil profile of the first station of df, with the sensors of df at their depth.

    Each sensor has the color of its curve in time_series (same column order), so this plot can
    replace the legend; hover a star to read its name. Sensor types side by side, so sensors at
    the same depth don't hide each other.
    stations_metadata: the "stations" part of the site metadata (layers of each station).
    """
    station = df.columns.get_level_values("station")[0]

    # Layers: one rectangle per layer (x from 0 to 1, from its top to its bottom), named on the left.
    rectangles, names, top = [], [], 0
    for layer, bottom in stations_metadata[station]["layers"].items():
        rectangles.append((0, top, 1, bottom, layer))
        names.append((0.02, (top + bottom) / 2, layer.replace("_", " ")))
        top = bottom
    soil = hv.Rectangles(rectangles, ["x", "depth", "x1", "depth1"], "layer")
    soil = soil.opts(color=hv.dim("layer").categorize(LAYER_COLORS, default="lightgrey"),
                     alpha=0.4, line_alpha=0)
    layer_names = hv.Labels(names, ["x", "depth"], "text").opts(text_align="left", text_font_size="8pt")

    # Sensors of this station shown in df, one column of stars per sensor type.
    sensor_types = sorted(set(df.columns.get_level_values("sensor_type")))
    points = []
    for i, column in enumerate(df.columns):
        column_station, sensor_type, depth, _, layer = column
        if column_station != station:
            continue
        x = (sensor_types.index(sensor_type) + 1) / (len(sensor_types) + 1)
        points.append((x, depth, sensor_label(column), COLORS[i % len(COLORS)]))
    sensors = hv.Points(points, ["x", "depth"], ["sensor", "color"])
    sensors = sensors.opts(color="color", marker="star", size=12, tools=["hover"])

    return (soil * layer_names * sensors).opts(
        title=station, ylabel="Depth (cm)", invert_yaxis=True, xaxis=None, xlim=(0, 1),
        show_legend=False, responsive=True, **options)


def station_map(df: pd.DataFrame, positions: dict, **options) -> hv.Overlay:
    """Every station seen from above in black; the stations of df in red, with their name.
    positions: {station: {easting, northing, elevation}} (station positions file)."""
    every_station = [(position["easting"], position["northing"]) for position in positions.values()]
    shown = []
    for station in sorted(set(df.columns.get_level_values("station"))):
        if station in positions:
            shown.append((positions[station]["easting"], positions[station]["northing"], station))

    black = hv.Points(every_station, ["easting", "northing"]).opts(color="black", size=5)
    red = hv.Points(shown, ["easting", "northing"], "station").opts(color="red", size=8)
    names = hv.Labels(shown, ["easting", "northing"], "station").opts(
        text_color="red", text_font_size="8pt", yoffset=6)  # 6 m above the point
    return (black * red * names).opts(data_aspect=1, xaxis=None, yaxis=None, responsive=True, **options)
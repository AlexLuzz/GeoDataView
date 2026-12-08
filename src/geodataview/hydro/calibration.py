"""Sensor calibrations: raw signal -> physical quantity. Series in, Series out."""

import pandas as pd


def polynomial(x: pd.Series, coefficients: list | dict) -> pd.Series:
    """c0 + c1*x + c2*x**2 + ...

    coefficients: a list [c0, c1, ...] or a dict {"c0": ..., "c1": ...}. The dict is read by key
    name, so the order of the keys in the JSON file doesn't matter.
    """
    if isinstance(coefficients, dict):
        coefficients = [coefficients[f"c{i}"] for i in range(len(coefficients))]
    return sum(c * x**i for i, c in enumerate(coefficients))

def cs616_vwc(period_us: pd.Series, coefficients: dict, temperature_c: pd.Series | None = None,
              valid: tuple = (0.0, 0.7)) -> pd.Series:
    """Volumetric water content (m3/m3) from the CS616 period (microseconds).

    1. Temperature correction (Campbell CS616 manual): the period is brought back to 20 degC,
           period + (20 - T) * (0.526 - 0.052 * period + 0.00136 * period**2)
       Where the temperature is missing (no CS229 at this depth, or a gap), the period is left
       uncorrected: we keep an approximate VWC rather than losing it.

    2. Calibration. Two forms exist in our files, recognised by their number of coefficients:
       - 2 coefficients {c0, c1}: VWC = (c1 * period + c0)**2.
         Square of a line, not a polynomial: a negative bracket has no meaning and gives NaN.
       - 3 or more {c0, c1, c2, ...}: VWC = c0 + c1*period + c2*period**2 + ...
    Values outside `valid` become NaN.
    """
    period = period_us
    if temperature_c is not None:
        correction = (20 - temperature_c) * (0.526 - 0.052 * period + 0.00136 * period**2)
        period = period + correction.fillna(0)

    if len(coefficients) == 2:
        bracket = coefficients["c1"] * period + coefficients["c0"]
        vwc = bracket.where(bracket >= 0) ** 2
    else:
        vwc = polynomial(period, coefficients)
    return vwc.where(vwc.between(*valid))


def tm5_vwc(permittivity, coefficients, valid=(0.0, 0.7)) -> pd.Series:
    """Volumetric water content (m3/m3) from the 5TM permittivity, polynomial calibration.
    Values outside `valid` become NaN."""
    vwc = polynomial(permittivity, coefficients)
    return vwc.where(vwc.between(*valid))


def cs229_suction(delta_t, coefficients, dt_range=(0.7, 3.5)) -> pd.Series:
    """Matric suction (kPa) from the CS229 heat dissipation dT (degC): log10(suction) = polynomial(dT).

    dt_range is the calibrated range. Below it (wetter than calibrated) dT is clipped to the lower
    bound, so the suction stays at its minimum; above it (drier) the result is NaN.
    """
    dt = delta_t.clip(lower=dt_range[0]).where(delta_t <= dt_range[1])
    return 10 ** polynomial(dt, coefficients)
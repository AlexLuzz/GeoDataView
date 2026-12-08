"""Sensor calibrations: raw signal -> physical quantity. Series in, Series out."""

import pandas as pd


def polynomial(x: pd.Series, coefficients: list[float]) -> pd.Series:
    """c0 + c1*x + c2*x**2 + ..."""
    return sum(c * x**i for i, c in enumerate(coefficients))


def cs616_vwc(period_us, c0, c1, temperature_c=None, valid=(0.0, 0.7)) -> pd.Series:
    """VWC (m3/m3) = (c1*period + c0)**2, period corrected to 20 degC if temperature is given
    (Campbell CS616 manual). Out-of-range values become NaN."""
    period = period_us
    if temperature_c is not None:
        period = period + (20 - temperature_c) * (0.526 - 0.052 * period + 0.00136 * period**2)
    bracket = c1 * period + c0
    vwc = bracket.where(bracket >= 0) ** 2
    return vwc.where(vwc.between(*valid))


def tm5_vwc(permittivity, coefficients, valid=(0.0, 0.7)) -> pd.Series:
    """VWC (m3/m3) from 5TM permittivity, polynomial calibration."""
    vwc = polynomial(permittivity, coefficients)
    return vwc.where(vwc.between(*valid))


def cs229_suction(delta_t_c, coefficients, dt_range=(0.7, 3.5)) -> pd.Series:
    """Suction (kPa), log10(suction) = polynomial(dT). Below the range: clipped (wet end);
    above: NaN (not calibrated)."""
    dt = delta_t_c.clip(lower=dt_range[0]).where(delta_t_c <= dt_range[1])
    return 10 ** polynomial(dt, coefficients)
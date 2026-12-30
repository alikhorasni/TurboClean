"""GPS validation gallery rules."""

from __future__ import annotations

import polars as pl

from ..contracts import CleanseRule


class GpsCoordinateCleaner(CleanseRule):
    """Null-out latitude/longitude values outside WGS-84 bounds."""

    name = "gps_bounds"

    def __init__(self, lat_column: str, lon_column: str) -> None:
        self.column = f"{lat_column},{lon_column}"
        self.lat_column = lat_column
        self.lon_column = lon_column
        self.parameters = {"lat_column": lat_column, "lon_column": lon_column}

    def apply(self, lf: pl.LazyFrame) -> pl.LazyFrame:
        lat = pl.col(self.lat_column)
        lon = pl.col(self.lon_column)
        return lf.with_columns(
            pl.when((lat < -90) | (lat > 90)).then(None).otherwise(lat).alias(self.lat_column),
            pl.when((lon < -180) | (lon > 180)).then(None).otherwise(lon).alias(self.lon_column),
        )

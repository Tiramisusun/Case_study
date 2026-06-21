import math

from sqlalchemy import text

TARGET_CELLS_ACROSS = 20


def compute_precision(min_lat: float, min_lng: float, max_lat: float, max_lng: float) -> int:
    """Pick a grid precision so the visible bbox is sliced into roughly
    TARGET_CELLS_ACROSS cells per side, regardless of zoom level — avoids the
    cliff you get from a static zoom->precision lookup table."""
    span = max(max_lat - min_lat, max_lng - min_lng)
    if span <= 0:
        return 6
    cell_size = span / TARGET_CELLS_ACROSS
    precision = round(-math.log10(cell_size))
    return max(0, min(6, precision))


def get_clusters(session, min_lat: float, min_lng: float, max_lat: float, max_lng: float, zoom: int = 0):
    precision = compute_precision(min_lat, min_lng, max_lat, max_lng)
    sql = text(
        """
        SELECT
            round(lat::numeric, :precision) AS grid_lat,
            round(lng::numeric, :precision) AS grid_lng,
            count(*) AS count,
            avg(lat) AS center_lat,
            avg(lng) AS center_lng
        FROM site_applications
        WHERE lat BETWEEN :min_lat AND :max_lat
          AND lng BETWEEN :min_lng AND :max_lng
        GROUP BY grid_lat, grid_lng
        """
    )
    rows = session.execute(
        sql,
        {
            "precision": precision,
            "min_lat": min_lat,
            "max_lat": max_lat,
            "min_lng": min_lng,
            "max_lng": max_lng,
        },
    ).all()
    return [
        {"lat": float(r.center_lat), "lng": float(r.center_lng), "count": r.count}
        for r in rows
    ]

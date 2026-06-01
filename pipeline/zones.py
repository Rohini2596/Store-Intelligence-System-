from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: float
    y: float

def center_of_box(xyxy):
    x1, y1, x2, y2 = xyxy
    return Point(x=(x1 + x2) / 2, y=(y1 + y2) / 2)

def inside_polygon(point: Point, polygon: list[tuple[int, int]]) -> bool:
    x, y = point.x, point.y
    inside = False
    j = len(polygon) - 1

    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]

        intersects = ((yi > y) != (yj > y)) and (
            x < ((xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi)
        )

        if intersects:
            inside = not inside

        j = i

    return inside

def crossed_vertical_line(previous: Point, current: Point, line_x: int):
    if previous.x < line_x <= current.x:
        return "RIGHT"

    if previous.x > line_x >= current.x:
        return "LEFT"

    return None

ENTRY_LINE_X = 900

CAMERA_ZONES = {
    "CAM1": {
        "SKINCARE": [(0, 120), (1500, 120), (1500, 900), (0, 900)],
    },
    "CAM2": {
        "MAKEUP": [(300, 120), (1800, 120), (1800, 980), (300, 980)],
    },
    "CAM5": {
        "BILLING_QUEUE": [(0, 100), (1100, 100), (1100, 1080), (0, 1080)],
    },
    "CAM4": {
        "ZONE_BACKROOM": [(0, 0), (1920, 0), (1920, 1080), (0, 1080)],
    },
}
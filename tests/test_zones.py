from pipeline.zones import (
    Point,
    center_of_box,
    inside_polygon,
    crossed_vertical_line,
)


def test_center_of_box():
    point = center_of_box((0, 0, 10, 10))
    assert point.x == 5
    assert point.y == 5


def test_inside_polygon():
    polygon = [(0, 0), (10, 0), (10, 10), (0, 10)]

    assert inside_polygon(Point(5, 5), polygon) is True
    assert inside_polygon(Point(20, 20), polygon) is False


def test_crossed_vertical_line_right():
    previous = Point(800, 100)
    current = Point(1000, 100)

    assert crossed_vertical_line(previous, current, 900) == "RIGHT"


def test_crossed_vertical_line_left():
    previous = Point(1000, 100)
    current = Point(800, 100)

    assert crossed_vertical_line(previous, current, 900) == "LEFT"


def test_crossed_vertical_line_none():
    previous = Point(700, 100)
    current = Point(800, 100)

    assert crossed_vertical_line(previous, current, 900) is None
from atomdance import Color


def test_color_from_floats():
    c = Color(0.5, 0.6, 0.7)
    assert abs(c.r - 0.5) < 0.01
    assert abs(c.g - 0.6) < 0.01
    assert abs(c.b - 0.7) < 0.01
    assert abs(c.a - 1.0) < 0.01


def test_color_from_rgba():
    c = Color(0.1, 0.2, 0.3, 0.4)
    assert abs(c.a - 0.4) < 0.01


def test_color_from_hex_string():
    c = Color("#ff0000")
    assert abs(c.r - 1.0) < 0.01
    assert abs(c.g - 0.0) < 0.01
    assert abs(c.b - 0.0) < 0.01
    assert abs(c.a - 1.0) < 0.01


def test_color_from_hex_string_with_alpha():
    c = Color("#00ff0080")
    assert abs(c.g - 1.0) < 0.01
    assert abs(c.a - 0.502) < 0.02


def test_color_from_short_hex():
    c = Color("#f00")
    assert abs(c.r - 1.0) < 0.01


def test_color_from_hex_int():
    c = Color(0xFF0000FF)
    assert abs(c.r - 1.0) < 0.01
    assert abs(c.a - 1.0) < 0.01


def test_color_from_tuple():
    c = Color((0.1, 0.2, 0.3))
    assert abs(c.r - 0.1) < 0.01
    assert abs(c.a - 1.0) < 0.01

    c4 = Color((0.1, 0.2, 0.3, 0.4))
    assert abs(c4.a - 0.4) < 0.01


def test_color_presets():
    assert abs(Color.RED.r - 1.0) < 0.01
    assert abs(Color.RED.g - 0.0) < 0.01
    assert abs(Color.BLUE.b - 1.0) < 0.01
    assert abs(Color.GREEN.g - 0.8) < 0.01
    assert abs(Color.TRANSPARENT.a - 0.0) < 0.01
    assert abs(Color.WHITE.r - 1.0) < 0.01
    assert abs(Color.BLACK.r - 0.0) < 0.01


def test_color_parses_preset_name_via_core():
    """`Color("red")` delegates to the core parser, which understands presets."""
    assert Color("red") == Color.RED
    assert Color("DARK_GRAY") == Color.DARK_GRAY
    # British spelling aliases round-trip through the core parser.
    assert Color("grey") == Color.GRAY


def test_color_with_alpha():
    c = Color.RED.with_alpha(0.5)
    assert abs(c.r - 1.0) < 0.01
    assert abs(c.a - 0.5) < 0.01


def test_color_lerp():
    c = Color.BLACK.lerp(Color.WHITE, 0.5)
    assert abs(c.r - 0.5) < 0.01
    assert abs(c.g - 0.5) < 0.01


def test_color_iteration():
    r, g, b, a = Color(0.1, 0.2, 0.3, 0.4)
    assert abs(r - 0.1) < 0.01
    assert abs(a - 0.4) < 0.01


def test_color_indexing():
    c = Color(0.1, 0.2, 0.3, 0.4)
    assert abs(c[0] - 0.1) < 0.01
    assert abs(c[3] - 0.4) < 0.01


def test_color_len():
    assert len(Color.RED) == 4


def test_color_equality():
    assert Color(1.0, 0.0, 0.0) == Color.RED
    assert Color.RED == (1.0, 0.0, 0.0, 1.0)
    assert Color.RED != Color.BLUE


def test_color_hash():
    s = {Color.RED, Color.BLUE, Color.RED}
    assert len(s) == 2


def test_color_repr():
    r = repr(Color.RED)
    assert "1.000" in r
    assert "0.000" in r

from milas.app import (
    StableLayoutMetrics,
    SIDEBAR_WIDTH,
    WIDE_LAYOUT_BREAKPOINT,
    choose_plot_font_family,
    choose_sidebar_font_family,
    usable_visualization_width,
    uses_stacked_layout,
)


def test_view_layout_switches_at_the_visualization_width_in_both_directions():
    breakpoint = WIDE_LAYOUT_BREAKPOINT

    # Narrowing and widening across the same width choose both views in turn.
    states = [
        uses_stacked_layout(width)
        for width in (breakpoint - 1, breakpoint + 1, breakpoint - 1)
    ]
    assert states == [True, False, True]
    # A visible stacked-view scrollbar should not prevent switching back to 2×2.
    assert uses_stacked_layout(breakpoint - 14, scrollbar_width=15) is False


def test_transient_window_activation_measurement_cannot_change_layout():
    stable = StableLayoutMetrics(required_samples=3)
    maximized = (1920, 1080, WIDE_LAYOUT_BREAKPOINT + 20, 1023, 1.0, "zoomed")
    transient = (1920, 1080, WIDE_LAYOUT_BREAKPOINT - 80, 1023, 1.0, "zoomed")

    assert stable.observe(maximized) is False
    assert stable.observe(maximized) is False
    # A one-off stale width while focus returns is not considered settled.
    assert stable.observe(transient) is False
    assert stable.observe(maximized) is False
    assert stable.observe(maximized) is False
    assert stable.observe(maximized) is True
    assert transient[2] < WIDE_LAYOUT_BREAKPOINT
    # The maximized top-level client width still provides enough host width,
    # even if Tk's child canvas reported a stale narrow width during activation.
    assert uses_stacked_layout(usable_visualization_width(maximized[0])) is False


def test_genuine_narrow_resize_is_accepted_after_stable_measurements():
    stable = StableLayoutMetrics(required_samples=3)
    narrow = (1100, 850, 760, 700, 1.25, "normal")

    assert stable.observe(narrow) is False
    assert stable.observe(narrow) is False
    assert stable.observe(narrow) is True
    assert uses_stacked_layout(usable_visualization_width(narrow[0])) is True


def test_visualization_width_uses_client_area_and_existing_sidebar_spacing():
    breakpoint = WIDE_LAYOUT_BREAKPOINT
    window_chrome_inside_client = 24 + SIDEBAR_WIDTH + 12

    assert usable_visualization_width(breakpoint + window_chrome_inside_client) == breakpoint
    assert uses_stacked_layout(
        usable_visualization_width(breakpoint + window_chrome_inside_client - 1)
    ) is True


def test_new_configure_sequence_resets_transient_measurement_history():
    stable = StableLayoutMetrics(required_samples=3)
    narrow = (1100, 850, 760, 700, 1.25, "normal")
    assert stable.observe(narrow) is False
    assert stable.observe(narrow) is False

    stable.reset()

    assert stable.observe(narrow) is False


def test_sidebar_font_prefers_matplotlib_sans_and_skips_bitmap_families():
    assert choose_sidebar_font_family(
        ["TkFixedFont", "DejaVu Sans Mono", "DejaVu Sans"],
        "DejaVu Sans", "TkFixedFont",
    ) == "DejaVu Sans"
    assert choose_sidebar_font_family(
        ["Fixed", "Arial"], "Unavailable Sans", "Fixed",
    ) == "Arial"


def test_plot_font_uses_available_family_or_bundled_fallback():
    assert choose_plot_font_family("DejaVu Serif") == "DejaVu Serif"
    assert choose_plot_font_family("MiLaS Missing Font Test") == "DejaVu Sans"


def test_rounded_panel_borders_fit_inside_the_figure():
    from matplotlib.figure import Figure
    from milas.app import MainWindow, WIDE_CANVAS_SIZE, STACKED_CANVAS_SIZE

    for narrow, size in ((False, WIDE_CANVAS_SIZE), (True, STACKED_CANVAS_SIZE)):
        fig = Figure(figsize=(size[0] / 100, size[1] / 100), dpi=100)
        cells = MainWindow._create_plot_grid(None, fig, narrow)
        panels, titles = MainWindow._add_dashboard_panels(fig, cells, full_width=narrow)
        assert len(panels) == len(titles) == 4
        for panel in panels:
            box = panel.get_window_extent()
            assert box.x0 >= 1 and box.y0 >= 1
            assert box.x1 <= size[0] - 1 and box.y1 <= size[1] - 1
            assert panel.get_boxstyle().rounding_size == 8


def test_sidebar_uses_antialiased_dashboard_panel_surface():
    import numpy as np
    from matplotlib.colors import to_rgb
    from milas.app import render_sidebar_panel, PANEL_BG, SIDEBAR_BG

    image = render_sidebar_panel(330, 685, 30)
    assert image.shape == (685, 330, 3)
    background = np.rint(np.array(to_rgb(SIDEBAR_BG)) * 255).astype(np.uint8)
    body = np.rint(np.array(to_rgb(PANEL_BG)) * 255).astype(np.uint8)
    np.testing.assert_array_equal(image[-1, 0], background)
    np.testing.assert_array_equal(image[-15, 15], body)
    # The curved edge contains intermediate rasterized colors, not a binary polygon.
    assert len(np.unique(image[-12:, :12].reshape(-1, 3), axis=0)) > 8
    np.testing.assert_allclose(image[-12:, :12], image[-12:, -12:][:, ::-1], atol=1)


def test_stacked_panels_follow_dashboard_order_and_compact_pixel_heights():
    import pytest
    from matplotlib.figure import Figure
    from milas.app import (
        MainWindow, STACKED_CANVAS_SIZE, STACKED_PANEL_HEIGHTS, DASHBOARD_GAP,
    )

    width, height = STACKED_CANVAS_SIZE
    fig = Figure(figsize=(width / 100, height / 100), dpi=100)
    globes, orbit, comparison, annual = MainWindow._create_plot_grid(None, fig, True)
    boxes = [cell.get_position(fig) for cell in (orbit, globes, annual, comparison)]
    assert [box.height * height for box in boxes] == pytest.approx(STACKED_PANEL_HEIGHTS)
    assert [(a.y0 - b.y1) * height for a, b in zip(boxes, boxes[1:])] == pytest.approx(
        [DASHBOARD_GAP] * 3
    )
    assert boxes[0].y1 == pytest.approx(1)
    assert boxes[-1].y0 == pytest.approx(0)
    assert boxes[2].x0 == pytest.approx(0)
    assert boxes[2].x1 == pytest.approx(1)


def test_wide_comparison_panel_precedes_annual_with_original_widths():
    import pytest
    from matplotlib.figure import Figure
    from milas.app import MainWindow, WIDE_CANVAS_SIZE, DASHBOARD_GAP

    width, height = WIDE_CANVAS_SIZE
    fig = Figure(figsize=(width / 100, height / 100), dpi=100)
    _, _, comparison, annual = MainWindow._create_plot_grid(None, fig, False)
    annual_box, comparison_box = [cell.get_position(fig) for cell in (annual, comparison)]
    assert annual_box.width * width == pytest.approx(864)
    assert comparison_box.width * width == pytest.approx(1000)
    assert (annual_box.x0 - comparison_box.x1) * width == pytest.approx(DASHBOARD_GAP)
    assert annual_box.y0 == pytest.approx(comparison_box.y0)

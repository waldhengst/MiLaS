from types import SimpleNamespace

from milas.app import MainWindow, RepeatingTimer


class _Timer:
    def __init__(self, active):
        self.active = active

    def isActive(self):
        return self.active


def test_paused_globes_are_blitted_after_a_canvas_redraw():
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    fig = Figure(figsize=(8, 4), dpi=100)
    canvas = FigureCanvasAgg(fig)
    first_axis, second_axis = fig.subplots(1, 2)
    for ax in (first_axis, second_axis):
        ax.set(xlim=(-1.08, 1.08), ylim=(-1.08, 1.48))
        ax.set_aspect("equal")
        ax._pole_axis_artists = []
        ax.set_title("Solstice", y=1.0, pad=0, va="bottom")
    canvas.draw()
    cached_boxes = []
    blit_calls = []

    class _Canvas:
        @staticmethod
        def copy_from_bbox(bbox):
            background = object()
            cached_boxes.append((bbox, background))
            return background

    window = SimpleNamespace(
        _canvas_resizing=False,
        _globe_backgrounds={},
        _rotation_timer=_Timer(active=False),
        globe_axes=[first_axis, second_axis],
        canvas=_Canvas(),
        _draw_globes=lambda axes: blit_calls.append("blit"),
    )

    MainWindow._cache_globe_backgrounds(window, SimpleNamespace(renderer=canvas.get_renderer()))

    assert len(window._globe_backgrounds) == 2
    for ax, (bbox, _) in zip(window.globe_axes, cached_boxes):
        assert bbox == ax.bbox
    assert len(cached_boxes) == 2
    assert blit_calls == ["blit"]
    assert window._rotation_timer.isActive() is False


def test_repeating_timer_does_not_restart_after_stop_in_callback():
    class _Root:
        def __init__(self):
            self.callbacks = {}
            self.next_id = 1

        def after(self, _delay, callback):
            callback_id = self.next_id
            self.next_id += 1
            self.callbacks[callback_id] = callback
            return callback_id

        def after_cancel(self, callback_id):
            self.callbacks.pop(callback_id, None)

        def run_next(self):
            callback_id, callback = self.callbacks.popitem()
            callback()

    root = _Root()
    calls = []
    timer = None

    def callback():
        calls.append("tick")
        timer.stop()

    timer = RepeatingTimer(root, 16, callback)
    timer.start()
    root.run_next()

    assert calls == ["tick"]
    assert not timer.isActive()
    assert root.callbacks == {}


def test_orbit_projection_preserves_plane_geometry_under_foreshortening():
    import numpy as np
    from milas.app import project_orbit
    from milas.model import orbit_xy

    x, y = orbit_xy(0.0679, np.linspace(0, 2 * np.pi, 600))
    u, v = project_orbit(x, y)
    # Undo the vertical foreshortening: a rotation cannot change distances.
    np.testing.assert_allclose(
        np.hypot(u, v / np.sin(np.deg2rad(15))), np.hypot(x, y),
    )
    np.testing.assert_allclose(project_orbit(0, 0), (0, 0))


def test_orbit_labels_avoid_nearby_markers_and_each_other():
    from itertools import combinations
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from milas.app import place_orbit_labels, project_orbit
    from milas.model import orbit_xy

    fig = Figure(figsize=(12, 3), dpi=100)
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes((0.02, 0.02, 0.96, 0.90))
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-0.4, 0.4)
    orbit = np.column_stack(project_orbit(*orbit_xy(0.0679, np.linspace(0, 2*np.pi, 600))))
    ax.plot(*orbit.T, label="Comparison (B)")
    legend = ax.legend(loc="lower right")
    events = [(project_orbit(*orbit_xy(0.0679, angle)), label)
              for angle, label in ((0, "Perihelion"), (0.03, "Dec"),
                                   (np.pi, "Aphelion"), (np.pi+0.03, "Jun"))]
    labels = place_orbit_labels(ax, events, orbit, legend)
    canvas.draw()
    renderer = canvas.get_renderer()
    boxes = [label.get_window_extent(renderer) for label in labels]
    assert all(not a.overlaps(b) for a, b in combinations(boxes, 2))
    assert all(not box.overlaps(legend.get_window_extent(renderer)) for box in boxes)
    marker_pixels = ax.transData.transform(np.asarray([xy for xy, _ in events]))
    assert all(not box.padded(8).contains(*point)
               for box in boxes for point in marker_pixels)


def test_orbit_body_sprites_have_transparent_edges_and_distinct_colors():
    import numpy as np
    from milas.app import orbit_body_image, REFERENCE_COLOR, COMPARISON_COLOR

    texture = np.full((20, 40, 3), 0.5)
    sun = orbit_body_image()
    reference = orbit_body_image(texture, REFERENCE_COLOR)
    comparison = orbit_body_image(texture, COMPARISON_COLOR)
    for sprite in (sun, reference, comparison):
        assert sprite.shape == (128, 128, 4)
        assert np.isfinite(sprite).all()
        assert sprite.min() >= 0 and sprite.max() <= 1
        assert sprite[0, 0, 3] == 0
        assert sprite[64, 64, 3] == 1
    assert reference[64, 64, 2] > reference[64, 64, 0]
    assert comparison[64, 64, 0] > comparison[64, 64, 2]


def test_orbit_event_tooltip_handles_labels_and_shared_markers():
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from milas.app import ORBIT_EVENT_DETAILS, orbit_event_tooltip

    fig = Figure(figsize=(6, 3), dpi=100)
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_subplot()
    ax.set(xlim=(0, 10), ylim=(0, 5))
    points = [((2, 2), "Dec", "Reference (A)"),
              ((2, 2), "Dec", "Comparison (B)"),
              ((2, 2), "Perihelion", "Reference (A)"),
              ((5, 2), "Jun", "Comparison (B)")]
    label = ax.annotate("Jun", (5, 2), xytext=(0, 30), textcoords="offset points")
    canvas.draw()
    renderer = canvas.get_renderer()
    labels = [(label, ((5, 2), "Jun"))]
    text = orbit_event_tooltip(ax, points, labels, *ax.transData.transform((2, 2)), renderer)
    assert "December solstice — Reference (A) / Comparison (B)" in text
    assert "Perihelion — Reference (A)" in text
    assert "June solstice" in orbit_event_tooltip(ax, points, labels,
                                                   *label.get_window_extent(renderer).get_points().mean(axis=0), renderer)
    assert not orbit_event_tooltip(ax, points, labels, *ax.transData.transform((9, 4)), renderer)
    for index, name in enumerate(ORBIT_EVENT_DETAILS):
        xy = (index + 1, 1)
        text = orbit_event_tooltip(ax, [(xy, name, "Comparison (B)")], [],
                                   *ax.transData.transform(xy), renderer)
        assert ORBIT_EVENT_DETAILS[name][0] in text
        assert ORBIT_EVENT_DETAILS[name][1] in text


def test_globe_axis_draws_only_visible_northward_extension():
    import numpy as np
    from matplotlib.figure import Figure
    from milas.app import draw_pole_extensions_2d

    ax = Figure().add_subplot()
    north = np.array([0., 0., 1.])
    # Near-side, edge-on, far-side visible, far-side hidden.
    for elevation, visible in ((40, True), (0, True), (-30, True), (-65, False)):
        angle = np.deg2rad(elevation)
        ax._rotation_state = {"camera": np.array([np.cos(angle), 0., np.sin(angle)])}
        draw_pole_extensions_2d(ax, north)
        assert len(ax.lines) == int(visible)
        assert len(ax.texts) == int(visible)
        if visible:
            x, y = ax.lines[0].get_data()
            np.testing.assert_allclose(x, 0.)
            assert 0 < y[0] < y[1]
            if elevation < 0:
                assert np.isclose(y[0], 1.)
            assert ax.texts[0].get_text() == "N"
            # The north label extends the projected axis, beyond its tip.
            np.testing.assert_allclose(ax.texts[0].get_position(), (0., y[1] + 0.15))


def test_globe_titles_stay_aligned_and_clear_north_label():
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from milas.app import draw_pole_extensions_2d

    fig = Figure(figsize=(9, 3.5), dpi=100)
    canvas = FigureCanvasAgg(fig)
    axes = fig.subplots(1, 2)
    for ax, name in zip(axes, ("June Solstice", "December Solstice")):
        ax.set(xlim=(-1.08, 1.08), ylim=(-1.08, 1.48))
        ax.set_aspect("equal")
        ax.set_title(name, fontsize=13.5, y=0.945, pad=0, va="bottom")
    canvas.draw()
    renderer = canvas.get_renderer()
    bottoms = []
    for elevation in (40, 0, -30, -65):
        angle = np.deg2rad(elevation)
        for ax in axes:
            ax._rotation_state = {"camera": np.array([np.cos(angle), 0., np.sin(angle)])}
            draw_pole_extensions_2d(ax, np.array([0., 0., 1.]))
        bounds = [ax.title.get_window_extent(renderer) for ax in axes]
        np.testing.assert_allclose(bounds[0].y0, bounds[1].y0)
        for ax, box in zip(axes, bounds):
            assert box.y0 >= ax.transData.transform((0, 1))[1] + 13.9
            for label in ax.texts:
                assert box.y0 >= label.get_window_extent(renderer).y1 + 6.9
        bottoms.append(bounds[0].y0)
    np.testing.assert_allclose(bottoms, bottoms[0])

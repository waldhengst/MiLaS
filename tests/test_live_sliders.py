from types import SimpleNamespace
import time
import tkinter as tk

import numpy as np
import pytest

from milas.app import GLOBE_RENDER_SIZE, MainWindow
from milas.model import simulate


def test_slider_updates_coalesce_and_use_latest_values():
    window = MainWindow.__new__(MainWindow)
    callbacks = {}
    updates = []

    def after(delay, callback):
        assert delay > 0
        token = object()
        callbacks[token] = callback
        return token

    window.root = SimpleNamespace(after=after, after_cancel=callbacks.pop)
    window._pending_plot_after_id = None
    window._canvas_resizing = False
    window._plot_steps = None
    window._plot_update_requested = False

    def update_steps(**kwargs):
        updates.append(window.value)
        return iter(())

    window._update_plot_steps = update_steps
    for value in (1, 2, 3):
        window.value = value
        window._schedule_plot_update()
    assert len(callbacks) == 1
    _, callback = callbacks.popitem()
    callback()
    assert updates == [3]
    assert window._pending_plot_after_id is None

    window.value = 4
    window._schedule_plot_update()
    window._canvas_resizing = True
    _, callback = callbacks.popitem()
    callback()
    assert updates == [3]
    assert len(callbacks) == 1
    window._canvas_resizing = False
    _, callback = callbacks.popitem()
    callback()
    assert updates == [3, 4]


def test_drag_updates_plots_before_release_and_retains_latest_value():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")

    def wait_for(condition):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            root.update()
            if condition():
                return
            time.sleep(0.01)
        pytest.fail("Timed out waiting for slider redraw")

    window = MainWindow(root)
    try:
        wait_for(lambda: window._initial_plot_created and not window._canvas_resizing)
        window._rotation_timer.stop()
        slider = window.e_slider
        axes = tuple(window.canvas.figure.axes)
        table = window.comparison_table
        left, right = slider._track_bounds()

        def expected_e():
            return slider.value() / 10000

        def plotted_e_matches():
            return (window._pending_plot_after_id is None
                    and window._plotted_parameters is not None
                    and window._plotted_parameters[0] == expected_e())

        slider_items = slider.find_all()
        slider._press(SimpleNamespace(x=left))
        slider._drag(SimpleNamespace(x=(left + right) / 2))
        wait_for(plotted_e_matches)
        assert slider._dragging
        assert slider.find_all() == slider_items
        assert all(ax._surface_artist.get_array().shape[0] == GLOBE_RENDER_SIZE
                   for ax in window.globe_axes)
        # Animation ticks must not change the frozen phase or redraw the globes.
        surfaces = [ax._surface_artist for ax in window.globe_axes]
        before = [artist.get_array() for artist in surfaces]
        phase = window._rotation_phase
        window._advance_rotation()
        assert window._rotation_phase == phase
        assert all(artist.get_array() is data for artist, data in zip(surfaces, before))
        assert tuple(window.canvas.figure.axes) == axes
        assert window.comparison_table is table
        assert table[1, 2].get_text().get_text() == f"{expected_e():.4f}"

        slider._release(SimpleNamespace(x=right))
        wait_for(plotted_e_matches)
        assert not slider._dragging
        assert all(ax._surface_artist.get_array().shape[0] == GLOBE_RENDER_SIZE
                   for ax in window.globe_axes)
        assert table[1, 2].get_text().get_text() == f"{expected_e():.4f}"
        result = simulate(expected_e(), window.tilt_slider.value() / 100,
                          window.phase_slider.value(), samples=360)
        np.testing.assert_array_equal(window._annual_lines[0].get_ydata(),
                                      result["annual_mean"])
        assert tuple(window.canvas.figure.axes) == axes
        partial = np.asarray(window.canvas.buffer_rgba()).copy()
        window.canvas.draw()
        np.testing.assert_array_equal(partial, np.asarray(window.canvas.buffer_rgba()))

        # Releasing at the already-previewed value needs no extra globe
        # redraw when rotation is paused and no parameter changed.
        slider._press(SimpleNamespace(x=left))
        wait_for(plotted_e_matches)
        before = [ax._surface_artist.get_array() for ax in window.globe_axes]
        slider._release(SimpleNamespace(x=left))
        wait_for(plotted_e_matches)
        assert all(ax._surface_artist.get_array() is data
                   for ax, data in zip(window.globe_axes, before))
        assert not window._rotation_timer.isActive()

        # With rotation enabled, real timer ticks leave the phase unchanged
        # until release, even while the previews are updated.
        window._toggle_rotation()
        slider._press(SimpleNamespace(x=right))
        phase = window._rotation_phase
        wait_for(plotted_e_matches)
        assert window._rotation_phase == phase
        assert window._rotation_timer.isActive()
        slider._release(SimpleNamespace(x=right))
        wait_for(lambda: window._rotation_phase != phase and plotted_e_matches())
        assert window._rotation_timer.isActive()
        assert all(ax._surface_artist.get_array().shape[0] == GLOBE_RENDER_SIZE
                   for ax in window.globe_axes)

        # SPACE can still change the persistent pause setting during a drag.
        slider._press(SimpleNamespace(x=left))
        window._toggle_rotation()
        slider._release(SimpleNamespace(x=left))
        wait_for(plotted_e_matches)
        assert not window._rotation_timer.isActive()

        # A focus loss ends an interrupted drag without changing resolution.
        slider._press(SimpleNamespace(x=right))
        wait_for(plotted_e_matches)
        slider._focus_out(None)
        root.update()
        wait_for(lambda: plotted_e_matches() and all(
            ax._surface_artist.get_array().shape[0] == GLOBE_RENDER_SIZE
            for ax in window.globe_axes
        ))
        assert not slider._dragging
        assert not window._rotation_timer.isActive()
    finally:
        window._close()


def test_release_prioritizes_latest_value_during_an_unfinished_preview():
    window = MainWindow.__new__(MainWindow)
    callbacks = {}
    updates = []

    def after(delay, callback):
        token = object()
        callbacks[token] = (delay, callback)
        return token

    def run_next():
        _, (delay, callback) = callbacks.popitem()
        callback()
        return delay

    window.root = SimpleNamespace(after=after, after_cancel=callbacks.pop)
    window._pending_plot_after_id = None
    window._canvas_resizing = False
    window._plot_steps = None
    window._plot_update_requested = False

    def update_steps(**kwargs):
        value = window.value
        updates.append(("start", value))
        yield
        updates.append(("finish", value))

    window._update_plot_steps = update_steps
    window.value = 1
    window._schedule_plot_update()
    run_next()
    assert updates == [("start", 1)]
    window.value = 2
    window._schedule_plot_update()
    assert len(callbacks) == 1
    window.value = 3
    window._schedule_plot_update(final=True)
    assert len(callbacks) == 1
    assert run_next() == 1
    run_next()
    assert updates == [("start", 1), ("start", 3), ("finish", 3)]
    assert window._plot_steps is None
    assert not callbacks

import time
import tkinter as tk

import pytest

from milas.app import MainWindow


def _pump(root, seconds=0):
    deadline = time.monotonic() + seconds
    while True:
        root.update()
        if time.monotonic() >= deadline:
            return
        time.sleep(0.01)


@pytest.fixture
def tooltip():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")
    try:
        root.geometry("420x240+40+40")
        window = MainWindow.__new__(MainWindow)
        window.root = root
        window._body_font = "TkDefaultFont"
        button = tk.Canvas(root, width=100, height=28, highlightthickness=0)
        button.place(x=20, y=30)
        other = tk.Entry(root)
        other.place(x=20, y=130)
        root.update()
        root.focus_force()
        root.event_generate("<Motion>", x=300, y=180, warp=True)
        _pump(root, 0.05)
        window._attach_button_tooltip(button, "Minimum eccentricity")
        yield root, button, other
    finally:
        root.destroy()


def _popups(root):
    return [child for child in root.winfo_children()
            if isinstance(child, tk.Toplevel) and child.wm_overrideredirect()]


def _hover(root, button, seconds=0.65):
    button.event_generate("<Motion>", x=12, y=12, warp=True)
    _pump(root, seconds)


def test_tooltip_only_appears_for_real_hover_not_keyboard_focus(tooltip):
    root, button, other = tooltip
    button.focus_force()
    _pump(root, 0.65)
    assert not _popups(root)
    _hover(root, button)
    assert len(_popups(root)) == 1
    other.event_generate("<Motion>", x=10, y=10, warp=True)
    _pump(root, 0.15)
    assert not _popups(root)


def test_click_hides_tooltip_without_focus_triggered_reopening(tooltip):
    root, button, _ = tooltip
    _hover(root, button)
    assert _popups(root)
    button.event_generate("<ButtonPress-1>", x=12, y=12)
    button.focus_force()
    button.event_generate("<ButtonRelease-1>", x=12, y=12)
    _pump(root, 0.65)
    assert not _popups(root)


@pytest.mark.parametrize("delay", [0.1, 0.65], ids=["pending", "visible"])
def test_window_focus_loss_cancels_tooltip(tooltip, delay):
    root, button, _ = tooltip
    second = tk.Toplevel(root)
    second.geometry("200x100+500+40")
    _pump(root, 0.05)
    root.focus_force()
    _hover(root, button, delay)
    assert bool(_popups(root)) == (delay > 0.5)
    second.focus_force()
    _pump(root, 0.65)
    assert not _popups(root)
    root.focus_force()
    _pump(root, 0.65)
    assert not _popups(root)


@pytest.mark.parametrize("delay", [0.1, 0.65], ids=["pending", "visible"])
def test_window_resize_with_unchanged_anchor_preserves_hover(tooltip, delay):
    root, button, _ = tooltip
    _hover(root, button, delay)
    assert bool(_popups(root)) == (delay > 0.5)
    root.geometry("520x260+40+40")
    _pump(root, 0.65)
    assert _popups(root)


@pytest.mark.parametrize("delay", [0.1, 0.65], ids=["pending", "visible"])
def test_moving_button_clears_tooltip(tooltip, delay):
    root, button, _ = tooltip
    _hover(root, button, delay)
    assert bool(_popups(root)) == (delay > 0.5)
    button.place_configure(x=26)
    _pump(root, 0.65)
    assert not _popups(root)


def test_unmapping_window_clears_tooltip(tooltip):
    root, button, _ = tooltip
    _hover(root, button)
    assert _popups(root)
    root.withdraw()
    _pump(root, 0.15)
    assert not _popups(root)


def test_mouse_focus_does_not_turn_into_keyboard_focus_on_window_switch(tooltip):
    from tkinter import font
    from milas.app import BUTTON_BORDER, BUTTON_FOCUS

    root, _, other = tooltip
    window = MainWindow.__new__(MainWindow)
    window._button_font = font.nametofont('TkDefaultFont')
    commands = []
    border = window._button(root, 'e max', lambda: commands.append(True))
    border.place(x=150, y=30, width=100)
    button = border.winfo_children()[0]
    second = tk.Toplevel(root)
    second.geometry('200x100+500+40')
    _pump(root, 0.1)
    root.focus_force()
    _hover(root, button, 0.1)
    button.event_generate('<ButtonPress-1>', x=12, y=8)
    _pump(root)
    button.event_generate('<ButtonRelease-1>', x=12, y=8)
    _pump(root)
    assert commands == [True]
    assert root.focus_get() is button
    other.event_generate('<Motion>', x=10, y=10, warp=True)
    _pump(root, 0.1)
    assert border.cget('bg') == BUTTON_BORDER
    second.focus_force()
    _pump(root, 0.1)
    assert root.focus_lastfor() is button
    root.focus_lastfor().focus_force()
    _pump(root, 0.1)
    assert root.focus_get() is button
    assert border.cget('bg') == BUTTON_BORDER

    other.focus_set()
    _pump(root, 0.1)
    other.event_generate('<KeyPress-Tab>')
    _pump(root, 0.1)
    assert root.focus_get() is button
    assert border.cget('bg') == BUTTON_FOCUS
    button.event_generate('<KeyPress-Return>')
    button.event_generate('<KeyRelease-Return>')
    _pump(root)
    assert commands == [True, True]
    second.focus_force()
    _pump(root, 0.1)
    assert border.cget('bg') == BUTTON_BORDER
    root.focus_lastfor().focus_force()
    _pump(root, 0.1)
    assert border.cget('bg') == BUTTON_FOCUS

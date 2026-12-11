from milas.app import VerticalScrollArea


class _Canvas:
    def __init__(self, width, height, content_height):
        self.width = width
        self.height = height
        self.content_height = content_height
        self.item_configurations = []
        self.options = {}

    def winfo_width(self):
        return self.width

    def winfo_height(self):
        return self.height

    def itemconfigure(self, _item_id, **kwargs):
        self.item_configurations.append(kwargs)

    def delete(self, _tag):
        pass

    def create_polygon(self, *_points, **_kwargs):
        pass

    def create_text(self, *_points, **_kwargs):
        pass

    def tag_lower(self, _tag):
        pass

    def configure(self, **kwargs):
        self.options.update(kwargs)


class _Inner:
    def __init__(self, canvas):
        self.canvas = canvas

    def winfo_reqheight(self):
        return self.canvas.content_height

    def winfo_reqwidth(self):
        return self.canvas.width - 2 * VerticalScrollArea.INSET_X


class _Scrollbar:
    def __init__(self):
        self.grid_calls = []
        self.remove_calls = 0
        self.fractions = None

    def set(self, first, last):
        self.fractions = (first, last)

    def grid(self, **kwargs):
        self.grid_calls.append(kwargs)

    def grid_remove(self):
        self.remove_calls += 1


def _scroll_area(width=330, viewport_height=700, content_height=647):
    area = VerticalScrollArea.__new__(VerticalScrollArea)
    area.canvas = _Canvas(width, viewport_height, content_height)
    area.inner = _Inner(area.canvas)
    area.scrollbar = _Scrollbar()
    area.window_id = 1
    area.title_font = None
    area.header_height = 30
    area.content_top = 35
    area._scroll_region_after_id = None
    area._scrollbar_visible = False
    area._draw_panel = lambda *_: None
    area.update_idletasks = lambda: None
    return area


def _recalculate(area):
    VerticalScrollArea._update_scroll_region(area)


def test_sidebar_scrollbar_stays_hidden_through_maximize_and_restore():
    area = _scroll_area(viewport_height=700, content_height=647)

    _recalculate(area)  # initial windowed state
    area.canvas.height = 1100
    _recalculate(area)  # maximized
    area.canvas.height = 700
    _recalculate(area)  # restored

    assert area._scrollbar_visible is False
    assert area.scrollbar.grid_calls == []
    assert area.scrollbar.remove_calls == 0
    assert area.canvas.options["scrollregion"] == (0, 0, 330, 700)
    assert all(config.get("height") == 0 for config in area.canvas.item_configurations)


def test_sidebar_scrollbar_appears_only_for_real_overflow_and_uses_content_extent():
    area = _scroll_area(viewport_height=500, content_height=647)

    _recalculate(area)

    assert area._scrollbar_visible is True
    assert area.scrollbar.grid_calls == [{"row": 0, "column": 1, "sticky": "ns"}]
    assert area.canvas.options["scrollregion"] == (0, 0, 330, 685)

    area.canvas.height = 700
    _recalculate(area)

    assert area._scrollbar_visible is False
    assert area.scrollbar.remove_calls == 1
    assert area.canvas.options["scrollregion"] == (0, 0, 330, 700)


def test_dark_scrollbar_elements_can_be_reused():
    import tkinter as tk
    from tkinter import ttk
    import pytest
    from milas.app import configure_dark_scrollbar, SCROLLBAR_STYLE, SIDEBAR_BG

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")
    try:
        style = ttk.Style(root)
        theme = style.theme_use()
        configure_dark_scrollbar(root)
        configure_dark_scrollbar(root)
        commands = []
        bar = ttk.Scrollbar(root, orient='vertical', style=SCROLLBAR_STYLE,
                            command=lambda *args: commands.append(args))
        bar.pack(fill='y', expand=True)
        bar.set(0.2, 0.6)
        root.geometry('100x400')
        root.update()
        assert style.theme_use() == theme
        assert style.lookup(SCROLLBAR_STYLE, 'troughcolor') == SIDEBAR_BG
        assert bar.get() == (0.2, 0.6)
        x, y = bar.winfo_width() // 2, bar.winfo_height() // 3
        assert bar.identify(x, y).endswith('thumb')
        bar.event_generate('<ButtonPress-1>', x=x, y=y)
        bar.event_generate('<B1-Motion>', x=x, y=y + 30)
        bar.event_generate('<ButtonRelease-1>', x=x, y=y + 30)
        root.update()
        assert commands and commands[-1][0] == 'moveto'
        assert float(commands[-1][1]) > 0.2
    finally:
        root.destroy()

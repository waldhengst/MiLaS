"""MiLaS: Milanković Lab for Solar Insolation, an interactive exploration of Earth's orbit, seasons, and solar insolation."""

from __future__ import annotations

import time
from importlib.metadata import PackageNotFoundError, version
import tomllib
from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
import numpy as np
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib import colormaps, font_manager, rcParams
from matplotlib import image as mpl_image
from matplotlib.cm import ScalarMappable
from matplotlib.colors import TwoSlopeNorm, to_rgb
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.markers import MarkerStyle
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from matplotlib.patheffects import Normal, Stroke
from matplotlib.transforms import Affine2D, Bbox

from .model import (
    simulate, orbit_xy, true_anomaly_on_date, season_orientation,
    quick_compare_values,
    TODAY_ECCENTRICITY, TODAY_OBLIQUITY_DEG, TODAY_WINTER_SOLSTICE_DEG,
)


# Pixel dimensions measured from the 1920×1080 reference layout.
WIDE_CANVAS_SIZE = (1872, 1023)
# Keep the existing wide/stacked breakpoint in terms of the former host width.
WIDE_LAYOUT_BREAKPOINT = 1574
DASHBOARD_SIDEBAR_WIDTH = 536
DASHBOARD_ROW_HEIGHTS = (327, 348, 332)
DASHBOARD_GAP = 8
STACKED_PANEL_HEIGHTS = (350, 500, 394, 350)  # Orbit, globes, annual, table.
STACKED_PANEL_GAP = DASHBOARD_GAP
STACKED_CANVAS_SIZE = (
    833, sum(STACKED_PANEL_HEIGHTS) + 3 * STACKED_PANEL_GAP,
)
SIDEBAR_WIDTH = 306
GLOBE_RENDER_SIZE = 160
WINDOW_ICON_SIZES = (16, 20, 22, 24, 28, 32, 40, 48, 64, 96, 128)
APP_SHORT_NAME = "MiLaS"
APP_FULL_NAME = "Milanković Lab for Solar Insolation"
APP_SUBTITLE = (
    "The Milanković Lab: Explore Earth’s orbit, seasons, and solar insolation interactively."
)
# Shared palette for Tk controls and Matplotlib visualizations.
SIDEBAR_BG = "#0b1520"
PANEL_BG = "#101e2b"
PANEL_ALT_BG = "#152535"
PANEL_HEADER_BG = "#1c3043"
PANEL_BORDER = "#30475b"
PANEL_CORNER_RADIUS = 8
PANEL_BOX_STYLE = f"round,pad=0,rounding_size={PANEL_CORNER_RADIUS}"
PANEL_EDGE_INSET = 1.5
TEXT_PRIMARY = "#e8eff6"
TEXT_LIGHT = "#aabccf"
REFERENCE_COLOR = "#54b5ff"
COMPARISON_COLOR = "#ffab57"
REFERENCE_HEADER_BG = "#164e80"
COMPARISON_HEADER_BG = "#75451d"
SLIDER_TRACK = "#394f64"
BUTTON_BG = "#20384e"
BUTTON_HOVER_BG = "#2d4b65"
BUTTON_PRESSED_BG = "#395f7e"
BUTTON_BORDER = PANEL_BORDER
BUTTON_HOVER_BORDER = "#6e91b0"
BUTTON_FOCUS = REFERENCE_COLOR
BUTTON_STATE_COLORS = {
    "normal": (BUTTON_BG, "#f2f4f6"),
    "hover": (BUTTON_HOVER_BG, "#ffffff"),
    "pressed": (BUTTON_PRESSED_BG, "#ffffff"),
    "disabled": (BUTTON_BG, "#c7cbd0"),
}


def project_orbit(x, y):
    """Orthographic view of the orbital plane from a fixed camera angle.

    Rotate in the plane, then foreshorten the vertical component by the
    sine of the viewing elevation. The input coordinates remain in AU.
    """
    azimuth = np.deg2rad(-58)
    elevation = np.deg2rad(15)
    x, y = np.asarray(x), np.asarray(y)
    return (
        -np.sin(azimuth) * x + np.cos(azimuth) * y,
        -np.sin(elevation) * (np.cos(azimuth) * x + np.sin(azimuth) * y),
    )



def place_orbit_labels(ax, events, obstacles, legend):
    """Place event labels in display coordinates, clear of paths and markers."""
    ax.apply_aspect()
    renderer = ax.figure.canvas.get_renderer()
    # The axis is aspect-constrained; use its full allocated rectangle for labels.
    available = ax.figure.transFigure.transform_bbox(ax.get_position(original=True))
    available = available.padded(-8)
    occupied = [legend.get_window_extent(renderer).padded(6)]
    points = ax.transData.transform(np.asarray(obstacles))
    points = points[np.isfinite(points).all(axis=1)]
    # Path samples need less clearance than the 16-pixel event markers.
    marker_points = ax.transData.transform(np.asarray([xy for xy, _ in events]))
    center = ax.transData.transform((0, 0))
    labels = []
    for (xy, label), anchor in zip(events, marker_points):
        text = ax.annotate(label, xy, xytext=(0, 0), textcoords="offset pixels",
                           ha="center", va="center", color=COMPARISON_COLOR,
                           fontsize=10, zorder=35, annotation_clip=False)
        size = text.get_window_extent(renderer)
        half_w, half_h = size.width / 2, size.height / 2
        outward = np.arctan2(*(anchor - center)[::-1])
        offsets = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8)
        # Check candidates in the original gap/turn order, but evaluate
        # their rectangular collisions in one vectorized operation.
        angles = outward + np.asarray(offsets) * np.pi / 8
        directions = np.column_stack((np.cos(angles), np.sin(angles)))
        gaps = np.asarray((12, 22, 36, 54, 76, 105, 145))
        distances = (gaps[:, None] + np.abs(directions[:, 0]) * half_w
                     + np.abs(directions[:, 1]) * half_h)
        deltas = (distances[..., None] * directions).reshape(-1, 2)
        centers = anchor + deltas
        lower = centers - (half_w + 3, half_h + 3)
        upper = centers + (half_w + 3, half_h + 3)
        valid = ((lower >= available.p0) & (upper <= available.p1)).all(axis=1)
        for other in occupied:
            valid &= ((upper < other.p0) | (lower > other.p1)).any(axis=1)
        chosen = None
        for index in np.flatnonzero(valid):
            lo, hi = lower[index] - 5, upper[index] + 5
            hits = ((points[:, 0] >= lo[0]) & (points[:, 0] <= hi[0])
                    & (points[:, 1] >= lo[1]) & (points[:, 1] <= hi[1]))
            if not hits.any():
                chosen = (deltas[index], Bbox.from_extents(*lower[index], *upper[index]))
                break
        if chosen is None:
            # Keep the label visible even if an unusually small viewport cannot
            # accommodate every annotation. The fixed dashboard sizes normally can.
            delta = np.array([np.cos(outward), np.sin(outward)]) * 30
            text.set_position(tuple(delta))
        else:
            delta, box = chosen
            text.set_position(tuple(delta))
            occupied.append(box)
        # A short leader identifies the exact point even when labels are shifted.
        ax.annotate("", xy, xytext=tuple(delta), textcoords="offset pixels",
                    arrowprops=dict(arrowstyle="-", color=COMPARISON_COLOR,
                                    alpha=0.65, lw=0.8, shrinkA=5, shrinkB=7),
                    zorder=22, annotation_clip=False)
        text.set_path_effects([Stroke(linewidth=2.5, foreground=PANEL_BG), Normal()])
        labels.append(text)
    return labels

ORBIT_EVENT_DETAILS = {
    "Dec": ("December solstice", "Northern Hemisphere winter solstice; the Sun reaches its southernmost declination."),
    "Mar": ("March equinox", "The Sun crosses the celestial equator northward."),
    "Jun": ("June solstice", "Northern Hemisphere summer solstice; the Sun reaches its northernmost declination."),
    "Sep": ("September equinox", "The Sun crosses the celestial equator southward."),
    "Perihelion": ("Perihelion", "Earth is closest to the Sun along its orbit."),
    "Aphelion": ("Aphelion", "Earth is farthest from the Sun along its orbit."),
}


def orbit_event_tooltip(ax, points, labels, x, y, renderer):
    """Explain a label or the nearest event marker, including shared points."""
    matches = []
    for artist, (_, name) in labels:
        if artist.get_window_extent(renderer).contains(x, y):
            matches = [(name, "Comparison (B)")]
            break
    if not matches and points:
        positions = ax.transData.transform([xy for xy, _, _ in points])
        distances = np.linalg.norm(positions - (x, y), axis=1)
        nearest = int(np.argmin(distances))
        if distances[nearest] <= 9:
            # Report both events when markers are effectively coincident.
            shared = np.linalg.norm(positions - positions[nearest], axis=1) <= 2
            matches = [(name, series) for (_, name, series), hit
                       in zip(points, shared) if hit]
    grouped = {}
    for name, series in matches:
        grouped.setdefault(name, []).append(series)
    return "\n\n".join(
        f"{ORBIT_EVENT_DETAILS[name][0]} — {' / '.join(series)}\n"
        f"{ORBIT_EVENT_DETAILS[name][1]}"
        for name, series in grouped.items()
    )


def uses_stacked_layout(available_width, scrollbar_width=0):
    """Return whether the visualization viewport is too narrow for the wide dashboard."""
    return available_width + scrollbar_width < WIDE_LAYOUT_BREAKPOINT


def usable_visualization_width(client_width):
    """Derive the visualization host width from the top-level client width.

    Tk child-widget geometry can lag a top-level Configure/activation event.
    The sidebar and shell spacing are fixed, so the window client width gives
    the settled width available to the visualization scroll container.
    """
    shell_padding = 12 * 2
    visualization_gap = 12
    return max(
        0,
        client_width - shell_padding - SIDEBAR_WIDTH - visualization_gap,
    )


class StableLayoutMetrics:
    """Require repeated identical window measurements before changing layout."""

    def __init__(self, required_samples=3):
        self.required_samples = required_samples
        self._candidate = None
        self._sample_count = 0

    def reset(self):
        self._candidate = None
        self._sample_count = 0

    def observe(self, metrics):
        metrics = tuple(metrics)
        if metrics == self._candidate:
            self._sample_count += 1
        else:
            self._candidate = metrics
            self._sample_count = 1
        return self._sample_count >= self.required_samples


def startup_window_height(screen_height, preferred=960, reserved=120):
    """Pick a taller startup height while leaving room for desktop chrome."""
    return max(1, min(preferred, screen_height - reserved))


_NON_SCALABLE_FONT_HINTS = (
    "bitmap", "fixed", "mono", "pixel", "terminal", "courier", "console",
)


def choose_sidebar_font_family(available_families, matplotlib_family, default_family):
    """Prefer Matplotlib's sans font, then a known scalable system sans face."""
    available = {str(name).casefold(): str(name) for name in available_families}
    candidates = (
        matplotlib_family,
        "DejaVu Sans",
        "Segoe UI",
        "Arial",
        "Liberation Sans",
        "Noto Sans",
        "Ubuntu",
        "Cantarell",
        "Helvetica Neue",
        "Helvetica",
        default_family,
    )
    for candidate in candidates:
        if not candidate:
            continue
        family = available.get(str(candidate).casefold())
        if family and not any(hint in family.casefold() for hint in _NON_SCALABLE_FONT_HINTS):
            return family
    for family in available_families:
        name = str(family)
        if not any(hint in name.casefold() for hint in _NON_SCALABLE_FONT_HINTS):
            return name
    return str(default_family)


def choose_plot_font_family(sidebar_family):
    """Use the Tk face in plots only when Matplotlib can resolve it."""
    try:
        return font_manager.FontProperties(
            fname=font_manager.findfont(
                font_manager.FontProperties(family=[sidebar_family]),
                fallback_to_default=False,
            ),
        ).get_name()
    except ValueError:
        # Matplotlib bundles this scalable face, unlike Tk's platform aliases.
        return "DejaVu Sans"


class RepeatingTimer:
    """Small Tk scheduler matching the start/stop interface used by the app."""

    def __init__(self, root, interval_ms, callback):
        self.root = root
        self.interval_ms = interval_ms
        self.callback = callback
        self._after_id = None
        self._active = False

    def _run(self):
        if not self._active:
            self._after_id = None
            return
        self._after_id = None
        self.callback()
        if self._active:
            try:
                self._after_id = self.root.after(self.interval_ms, self._run)
            except tk.TclError:
                self._after_id = None
                self._active = False

    def start(self):
        if not self._active:
            self._active = True
            self._after_id = self.root.after(self.interval_ms, self._run)

    def stop(self):
        self._active = False
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def isActive(self):
        return self._active


def add_panel_surface(fig, shape, header_height):
    """Draw the shared panel background, clipped header and outline in pixels."""
    left, bottom, width, height = shape
    transform = Affine2D().scale(1 / fig.bbox.width, 1 / fig.bbox.height) + fig.transFigure
    style = dict(boxstyle=PANEL_BOX_STYLE, transform=transform,
                 linewidth=0.8, clip_on=False)
    panel = FancyBboxPatch((left, bottom), width, height,
                           facecolor=PANEL_BG, edgecolor="none", zorder=-10, **style)
    fig.add_artist(panel)
    header = Rectangle((left, bottom + height - header_height), width, header_height,
                       transform=transform, facecolor=PANEL_HEADER_BG,
                       edgecolor=PANEL_BORDER, linewidth=0.8, zorder=2.1)
    fig.add_artist(header)
    header.set_clip_path(panel)
    outline = FancyBboxPatch((left, bottom), width, height,
                             facecolor="none", edgecolor=PANEL_BORDER, zorder=2.2, **style)
    fig.add_artist(outline)
    return outline


def render_sidebar_panel(width, height, header_height):
    """Rasterize the sidebar surface with the dashboard's Agg renderer."""
    # Round upward by one floating-point step so Agg never truncates a pixel.
    figsize = np.nextafter(np.array([width, height]) / 100, np.inf)
    fig = Figure(figsize=figsize, dpi=100, facecolor=SIDEBAR_BG)
    canvas = FigureCanvasAgg(fig)
    inset = PANEL_EDGE_INSET
    add_panel_surface(fig, (inset, inset, width - 2 * inset, height - 2 * inset),
                      header_height)
    canvas.draw()
    return np.asarray(canvas.buffer_rgba())[..., :3].copy()


SCROLLBAR_STYLE = "MiLaS.Vertical.TScrollbar"


def configure_dark_scrollbar(master):
    """Use colorable Tk elements without changing the application's theme."""
    style = ttk.Style(master)
    prefix = "MiLaS.Scrollbar."
    for element in ("trough", "uparrow", "downarrow", "thumb"):
        name = prefix + element
        if name not in style.element_names():
            style.element_create(name, "from", "clam", element)
    style.layout(SCROLLBAR_STYLE, [(prefix + "trough", {
        "sticky": "ns", "children": [
            (prefix + "uparrow", {"side": "top", "sticky": ""}),
            (prefix + "downarrow", {"side": "bottom", "sticky": ""}),
            (prefix + "thumb", {"sticky": "nswe"}),
        ],
    })])
    style.configure(SCROLLBAR_STYLE, background=SLIDER_TRACK,
                    troughcolor=SIDEBAR_BG, bordercolor=SIDEBAR_BG,
                    lightcolor=SLIDER_TRACK, darkcolor=SLIDER_TRACK,
                    arrowcolor=TEXT_LIGHT, arrowsize=12, gripcount=0)
    style.map(SCROLLBAR_STYLE, background=[("active", BUTTON_HOVER_BORDER)])


def create_vertical_scrollbar(master, command):
    # Windows draws classic Tk scrollbars natively, ignoring custom colors.
    if master.tk.call("tk", "windowingsystem") == "win32":
        configure_dark_scrollbar(master)
        return ttk.Scrollbar(master, orient="vertical", command=command,
                             style=SCROLLBAR_STYLE, takefocus=False)
    return tk.Scrollbar(master, orient="vertical", command=command,
                        background=SLIDER_TRACK, troughcolor=SIDEBAR_BG,
                        activebackground=BUTTON_HOVER_BORDER, highlightthickness=0,
                        borderwidth=0, relief="flat")


def position_tooltip(window, root, x, y, *, above):
    """Keep a popup inside the application instead of the primary screen.

    Root coordinates include the monitor's offset on the virtual desktop.
    The explicit plus signs keep negative coordinates absolute in Tk geometry.
    """
    left, top = root.winfo_rootx(), root.winfo_rooty()
    right, bottom = left + root.winfo_width(), top + root.winfo_height()
    width, height = window.winfo_reqwidth(), window.winfo_reqheight()
    if y + height > bottom:
        y = above - height
    x = max(left, min(x, right - width))
    y = max(top, min(y, bottom - height))
    window.geometry(f"+{x}+{y}")


class VerticalScrollArea(tk.Frame):
    """Canvas-backed sidebar with an auto-hidden scrollbar and rounded panel."""

    INSET_X = 8
    INSET_Y = 3

    def __init__(self, master, *, background, title_font, width=None):
        super().__init__(master, background=background, width=width or 1)
        self.title_font = title_font
        self.header_height = max(30, title_font.metrics("linespace") + 4)
        self.content_top = self.header_height + 5
        if width:
            # The scroll area contains grid-managed children; lock its width
            # through the matching geometry manager during parent resizes.
            self.grid_propagate(False)
        self.canvas = tk.Canvas(
            self, background=background, borderwidth=0, highlightthickness=0,
        )
        self.scrollbar = create_vertical_scrollbar(self, self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._scrollbar_changed)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.inner = tk.Frame(self.canvas, background=PANEL_BG)
        self.window_id = self.canvas.create_window(
            (self.INSET_X, self.content_top), window=self.inner, anchor="nw",
        )
        self._scroll_region_after_id = None
        self._scrollbar_visible = False
        self._panel_image = None
        self._panel_image_size = None
        self.inner.bind(
            "<Configure>", self._schedule_scroll_region_update, add="+",
        )
        self.canvas.bind("<Configure>", self._resize_inner, add="+")

    def _scrollbar_changed(self, first, last):
        # Keep the thumb synchronized, but decide visibility from settled pixel
        # geometry below. Fractions can be stale while Tk processes a resize.
        self.scrollbar.set(first, last)

    def _resize_inner(self, _event=None):
        width = max(1, self.canvas.winfo_width())
        # Height 0 restores the Canvas window to the child's requested height.
        # This prevents a maximized viewport height from becoming stale content
        # height when the window is restored.
        self.canvas.itemconfigure(
            self.window_id, width=max(1, width - 2 * self.INSET_X), height=0,
        )
        self._schedule_scroll_region_update()

    def _schedule_scroll_region_update(self, _event=None):
        if self._scroll_region_after_id is None:
            self._scroll_region_after_id = self.after_idle(
                self._update_scroll_region,
            )

    def _update_scroll_region(self, _event=None):
        self._scroll_region_after_id = None
        try:
            # Let Tk finish the current resize and width-dependent wrapping
            # before comparing the natural content height with the viewport.
            self.update_idletasks()
            width = max(1, self.canvas.winfo_width())
            viewport_height = max(1, self.canvas.winfo_height())
            self.canvas.itemconfigure(
                self.window_id, width=max(1, width - 2 * self.INSET_X), height=0,
            )
            self.update_idletasks()

            content_height = (max(1, self.inner.winfo_reqheight())
                              + self.content_top + self.INSET_Y)
            content_width = max(width, self.inner.winfo_reqwidth() + 2 * self.INSET_X)
            region_height = max(content_height, viewport_height)
            self.canvas.configure(
                scrollregion=(0, 0, content_width, region_height),
            )

            self._draw_panel(width, region_height)

            needs_scrollbar = content_height > viewport_height
            if needs_scrollbar and not self._scrollbar_visible:
                self.scrollbar.grid(row=0, column=1, sticky="ns")
                self._scrollbar_visible = True
            elif not needs_scrollbar and self._scrollbar_visible:
                self.scrollbar.grid_remove()
                self._scrollbar_visible = False
        except tk.TclError:
            # A pending idle callback can outlive this widget during shutdown.
            self._scroll_region_after_id = None

    def _draw_panel(self, width, height):
        size = (width, height, self.header_height)
        if width <= 4 or height <= 4 or size == self._panel_image_size:
            return
        rgb = render_sidebar_panel(*size)
        # Tk accepts PPM directly; no additional imaging dependency is needed.
        image_height, image_width = rgb.shape[:2]
        ppm = f"P6\n{image_width} {image_height}\n255\n".encode("ascii") + rgb.tobytes()
        self._panel_image = tk.PhotoImage(master=self.canvas, data=ppm, format="PPM")
        self.canvas.delete("sidebar-panel")
        self.canvas.create_image(0, 0, image=self._panel_image, anchor="nw", tags="sidebar-panel")
        self.canvas.create_text(
            18, PANEL_EDGE_INSET + self.header_height / 2, text="Orbital Parameters",
            anchor="w", font=self.title_font, fill=TEXT_PRIMARY, tags="sidebar-panel",
        )
        self.canvas.tag_lower("sidebar-panel")
        self._panel_image_size = size

    def scroll(self, units):
        self.canvas.yview_scroll(units, "units")


class DashboardCanvas(FigureCanvasTkAgg):
    """Exclude animated images from the static background of a full draw."""

    def draw(self):
        # Matplotlib includes animated AxesImages in a regular axes draw.
        # The draw-event callback paints them on a clean background instead.
        images = [image for ax in self.figure.axes for image in ax.images
                  if image.get_animated() and image.get_visible()]
        for image in images:
            image.set_visible(False)
        try:
            super().draw()
        finally:
            for image in images:
                image.set_visible(True)


class ParameterSlider(tk.Canvas):
    """A compact, theme-independent slider with an active track and round thumb."""

    def __init__(self, master, variable, minimum, maximum, *, background, accent):
        super().__init__(
            master, width=90, height=26, background=background, borderwidth=0,
            highlightthickness=0, takefocus=True, cursor="hand2",
        )
        self._accent = accent
        self._scale_variable = variable
        self._minimum = int(minimum)
        self._maximum = int(maximum)
        self._dragging = False
        self._focused = False
        self._hovered = False
        self._track_items = None
        self.bind("<Configure>", self._redraw, add="+")
        self.bind("<ButtonPress-1>", self._press, add="+")
        self.bind("<B1-Motion>", self._drag, add="+")
        self.bind("<ButtonRelease-1>", self._release, add="+")
        self.bind("<Enter>", self._enter, add="+")
        self.bind("<Leave>", self._leave, add="+")
        self.bind("<FocusIn>", self._focus_in, add="+")
        self.bind("<FocusOut>", self._focus_out, add="+")
        self.bind("<KeyPress>", self._key_change, add="+")
        self._scale_variable.trace_add("write", self._redraw)

    def get(self):
        return int(round(float(self._scale_variable.get())))

    value = get

    def set(self, value):
        value = min(self._maximum, max(self._minimum, int(round(float(value)))))
        if value != self.get():
            self._scale_variable.set(value)

    setValue = set

    def _track_bounds(self):
        width = max(1, self.winfo_width())
        return 9.0, max(10.0, width - 9.0)

    def _value_x(self):
        left, right = self._track_bounds()
        span = max(1, self._maximum - self._minimum)
        fraction = (self.get() - self._minimum) / span
        return left + fraction * (right - left)

    def _redraw(self, *_args):
        if not self.winfo_exists():
            return
        height = max(1, self.winfo_height())
        left, right = self._track_bounds()
        center_y = height / 2
        thumb_x = self._value_x()
        active = self._accent
        track = (left, center_y, right, center_y)
        fill = (left, center_y, thumb_x, center_y)
        thumb = (thumb_x - 6.5, center_y - 6.5,
                 thumb_x + 6.5, center_y + 6.5)
        thumb_style = dict(
            fill=TEXT_PRIMARY if not self._hovered else "#ffffff",
            outline=active if self._focused else TEXT_PRIMARY,
        )
        if self._track_items is None:
            self._track_items = (
                self.create_line(*track, fill=SLIDER_TRACK, width=4, capstyle="round"),
                self.create_line(*fill, fill=active, width=4, capstyle="round"),
                self.create_oval(*thumb, width=1.2, **thumb_style),
            )
        else:
            track_item, fill_item, thumb_item = self._track_items
            self.coords(track_item, *track)
            self.coords(fill_item, *fill)
            self.coords(thumb_item, *thumb)
            self.itemconfigure(thumb_item, **thumb_style)

    def _set_from_x(self, x):
        left, right = self._track_bounds()
        fraction = min(1.0, max(0.0, (x - left) / max(1.0, right - left)))
        self.set(self._minimum + fraction * (self._maximum - self._minimum))

    def _press(self, event):
        self._dragging = True
        self.focus_set()
        self._set_from_x(event.x)
        return "break"

    def _drag(self, event):
        if self._dragging:
            self._set_from_x(event.x)
        return "break"

    def _release(self, event):
        was_dragging = self._dragging
        self._dragging = False
        if was_dragging:
            self._set_from_x(event.x)
            self.event_generate("<<ParameterSliderReleased>>", when="tail")
        return "break"

    def _key_change(self, event):
        increments = {
            "Left": -1, "Down": -1, "Right": 1, "Up": 1,
            "Prior": 10, "Page_Up": 10, "Next": -10, "Page_Down": -10,
        }
        if event.keysym in increments:
            self.set(self.get() + increments[event.keysym])
        elif event.keysym == "Home":
            self.set(self._minimum)
        elif event.keysym == "End":
            self.set(self._maximum)
        else:
            return None
        return "break"

    def _enter(self, _event):
        self._hovered = True
        self._redraw()

    def _leave(self, _event):
        self._hovered = False
        self._redraw()

    def _focus_in(self, _event):
        self._focused = True
        self._redraw()

    def _focus_out(self, _event):
        self._focused = False
        if self._dragging:
            # End an interrupted drag even if the mouse release is lost.
            self._dragging = False
            self.event_generate("<<ParameterSliderReleased>>", when="tail")
        self._redraw()


def globe_screen_basis(camera):
    """Keep ecliptic north at the top while showing Earth's axial tilt."""
    camera = np.asarray(camera, dtype=float)
    north = np.array([0.0, 0.0, 1.0])
    up = north - np.dot(north, camera) * camera
    up /= np.linalg.norm(up)
    right = np.cross(up, camera)
    right /= np.linalg.norm(right)
    return right, up


def earth_map_basis(spin_axis):
    """Choose a stable longitude frame for comparing the same regions."""
    spin_axis = np.asarray(spin_axis, dtype=float)
    reference = np.array([1.0, 0.0, 0.0])
    prime_meridian = reference - np.dot(reference, spin_axis) * spin_axis
    if np.linalg.norm(prime_meridian) < 1e-8:
        reference = np.array([0.0, 1.0, 0.0])
        prime_meridian = reference - np.dot(reference, spin_axis) * spin_axis
    prime_meridian /= np.linalg.norm(prime_meridian)
    east = np.cross(spin_axis, prime_meridian)
    return prime_meridian, east


def draw_pole_extensions_2d(ax, direction):
    """Draw the visible northward axis extension, never the southward one."""
    for artist in getattr(ax, "_pole_axis_artists", []):
        artist.remove()
    if getattr(ax, "_earth_outline", None) is None:
        ax._earth_outline = Circle(
            (0, 0), 1.0, fill=False, edgecolor="#263746", linewidth=0.7,
            alpha=0.8, zorder=3,
        )
        ax._earth_outline.set_animated(True)
        ax.add_patch(ax._earth_outline)

    direction = np.asarray(direction, dtype=float)
    direction /= np.linalg.norm(direction)
    camera = ax._rotation_state["camera"]
    right, up = globe_screen_basis(camera)

    projected_axis = np.array([np.dot(direction, right), np.dot(direction, up)])
    projected_length = np.linalg.norm(projected_axis)
    artists = []
    # Draw only the northward extension. A far-side pole is hidden by the
    # sphere until its extension reaches the visible limb.
    end_radius = 1.24
    # Keep the fixed solstice title clear in nearly edge-on views. Only the
    # illustrative pole extension is shortened, never the projected tilt.
    if projected_length >= 0.12 and projected_axis[1] > 0:
        end_radius = min(
            end_radius, 1.20 / projected_axis[1] - 0.15 / projected_length,
        )
    start_radius = 1.0
    if np.dot(direction, camera) < 0 and projected_length > 0:
        start_radius = max(1.0, 1.0 / projected_length)
    if projected_length >= 0.12 and start_radius < end_radius:
        start = start_radius * projected_axis
        end = end_radius * projected_axis
        line, = ax.plot(
            [start[0], end[0]], [start[1], end[1]],
            color="#4c78a8", linewidth=2, zorder=4,
        )
        line.set_path_effects([
            Stroke(linewidth=3.8, foreground="white", alpha=0.9), Normal()
        ])
        line.set_animated(True)
        artists.append(line)
        projected_direction = projected_axis / projected_length
        label_position = end + 0.15 * projected_direction
        pole_label = ax.text(
            *label_position, "N",
            color="#245d8f", fontsize=10, fontweight="bold",
            ha="center", va="center", zorder=5,
        )
        pole_label.set_path_effects([
            Stroke(linewidth=2.5, foreground="white", alpha=0.95), Normal()
        ])
        pole_label.set_animated(True)
        artists.append(pole_label)
    ax._pole_axis_artists = artists


def render_globe_image(state, rotation_rad, size=GLOBE_RENDER_SIZE):
    """Rasterize an orthographic insolation-difference map for animation."""
    camera = state["camera"]
    axis = state["spin_axis"]
    texture = state["texture"]
    image_height, image_width = texture.shape[:2]
    prime_meridian = state["prime_meridian"]
    east = state["east"]
    # Projection, latitude sampling and illumination are fixed as the
    # geographic texture rotates. In the app, a new globe state or camera
    # change invalidates both, so a single cache is sufficient.
    key = (size, image_height, *camera, *axis, *prime_meridian, *east,
           state["declination"], state["reference_declination"],
           state["radius_au"], state["reference_radius_au"],
           id(state["cmap"]), id(state["norm"]))
    cached = state.get("_render_cache")
    if cached is None or cached[0] != key:
        right, up = globe_screen_basis(camera)
        coords = np.linspace(-1.0, 1.0, size, dtype=float)
        screen_x, screen_y = np.meshgrid(coords, coords)
        radius_sq = screen_x**2 + screen_y**2
        inside = radius_sq <= 1.0
        depth = np.sqrt(np.maximum(1.0 - radius_sq, 0.0))
        points = (screen_x[..., None] * right + screen_y[..., None] * up
                  + depth[..., None] * camera)
        latitude = np.arcsin(np.clip(points @ axis, -1.0, 1.0))
        texture_row = np.clip((0.5 - latitude / np.pi) * (image_height - 1),
                              0, image_height - 1)
        row0 = np.floor(texture_row).astype(int)
        row1 = np.minimum(row0 + 1, image_height - 1)
        row_fraction = (texture_row - row0)[..., None]
        latitude_deg = np.rad2deg(latitude)
        latitude_grid = np.abs((latitude_deg + 10.0) % 20.0 - 10.0) < 0.8
        cos_latitude, sin_latitude = np.cos(latitude), np.sin(latitude)
        solar_longitude = np.arctan2(points @ east, points @ prime_meridian)
        solar_cosine = np.cos(solar_longitude)
        cosine_zenith = (
            cos_latitude * np.cos(state["declination"]) * solar_cosine
            + sin_latitude * np.sin(state["declination"])
        )
        selected_insolation = (1361.0 / state["radius_au"]**2) * np.maximum(
            cosine_zenith, 0.0
        )
        reference_cosine_zenith = (
            cos_latitude * np.cos(state["reference_declination"]) * solar_cosine
            + sin_latitude * np.sin(state["reference_declination"])
        )
        reference_insolation = (
            1361.0 / state["reference_radius_au"]**2
            * np.maximum(reference_cosine_zenith, 0.0)
        )
        heat = state["cmap"](state["norm"](selected_insolation - reference_insolation))[..., :3]
        daylight = np.clip(cosine_zenith, 0.0, 1.0)
        cached = (key, points, inside, row0, row1, row_fraction, latitude_grid,
                  0.62 * heat, (0.78 + 0.22 * np.sqrt(daylight))[..., None])
        state["_render_cache"] = cached
    (_, points, inside, row0, row1, row_fraction, latitude_grid,
     heat, daylight) = cached

    cosine, sine = np.cos(rotation_rad), np.sin(rotation_rad)
    prime = cosine * prime_meridian + sine * east
    east_rotated = -sine * prime_meridian + cosine * east
    longitude = np.arctan2(points @ east_rotated, points @ prime)

    texture_col = (np.mod(longitude / (2 * np.pi) + 0.5, 1.0)
                   * (image_width - 1))
    col0 = np.floor(texture_col).astype(int)
    col1 = (col0 + 1) % image_width
    col_fraction = (texture_col - col0)[..., None]
    top = texture[row0, col0] * (1 - col_fraction) + texture[row0, col1] * col_fraction
    bottom = texture[row1, col0] * (1 - col_fraction) + texture[row1, col1] * col_fraction
    surface = top * (1 - row_fraction) + bottom * row_fraction

    surface *= daylight
    # Keep the difference colors prominent while revealing the Earth texture.
    rgb = np.clip(heat + 0.38 * surface, 0.0, 1.0)

    longitude_deg = np.rad2deg(longitude)
    longitude_grid = np.abs((longitude_deg + 15.0) % 30.0 - 15.0) < 0.9
    rgb[latitude_grid] = 0.78 * rgb[latitude_grid] + 0.22
    rgb[longitude_grid] = 0.84 * rgb[longitude_grid] + 0.16

    rgba = np.ones((size, size, 4), dtype=float)
    rgba[..., :3] = rgb
    rgba[..., 3] = inside
    return rgba


def orbit_body_image(texture=None, accent=None, size=128):
    """Render decorative, antialiased Sun or Earth sprites (not to scale)."""
    coords = np.linspace(-1, 1, size)
    x, y = np.meshgrid(coords, -coords)
    radius = np.hypot(x, y)
    if texture is None:
        # Smooth corona fading to transparency, with a bright photosphere.
        disk = np.clip((0.43 - radius) * size / 2 + 0.5, 0, 1)
        glow = 0.55 * np.exp(-((radius - 0.35) / 0.24)**2)
        glow *= np.clip((1 - radius) * 5, 0, 1)
        alpha = disk + (1 - disk) * glow
        core = np.sqrt(np.clip(1 - (radius / 0.43)**2, 0, 1))
        rgb = np.stack((np.ones_like(radius), 0.41 + 0.53 * core,
                        0.06 + 0.50 * core), axis=-1)
    else:
        # Fixed illustrative view; the orbit angle is not Earth's spin angle.
        r = radius / 0.91
        depth = np.sqrt(np.maximum(1 - r**2, 0))
        camera = np.array([0.75, -0.5, np.sqrt(1 - 0.75**2 - 0.5**2)])
        right, up = globe_screen_basis(camera)
        points = (x[..., None] / 0.91 * right + y[..., None] / 0.91 * up
                  + depth[..., None] * camera)
        lat = np.arcsin(np.clip(points[..., 2], -1, 1))
        lon = np.arctan2(points[..., 1], points[..., 0])
        h, w = texture.shape[:2]
        row = np.clip(np.rint((0.5 - lat / np.pi) * (h - 1)), 0, h - 1).astype(int)
        col = np.mod(np.rint((lon / (2 * np.pi) + 0.5) * w).astype(int), w)
        surface = texture[row, col, :3]
        tint = np.asarray(to_rgb(accent))
        # The existing map is grayscale: retain geographic detail in each tint.
        land = surface.mean(axis=-1, keepdims=True)
        rgb = tint * (0.28 + 0.60 * land) + 0.42 * land
        light = np.clip(0.42 + 0.58 * (0.75 * depth - 0.32 * x + 0.35 * y), 0.25, 1)
        rgb *= light[..., None]
        rim = np.clip((r - 0.89) / 0.11, 0, 1)[..., None]
        rgb = rgb * (1 - rim) + tint * rim
        alpha = np.clip((0.91 - radius) * size / 2 + 0.5, 0, 1)
    return np.dstack((np.clip(rgb, 0, 1), alpha))


def add_orbit_body(ax, xy, image, diameter, zorder):
    """Anchor a screen-sized sprite precisely at its projected coordinates."""
    artist = AnnotationBbox(
        OffsetImage(image, zoom=diameter / image.shape[0], dpi_cor=False,
                    interpolation="bilinear"),
        xy, frameon=False, pad=0, annotation_clip=False, zorder=zorder,
    )
    ax.add_artist(artist)
    return artist


def draw_insolation_globe(ax, latitudes_deg, longitudes_deg,
                           season, declination_deg, obliquity_deg, radius_au,
                           reference_declination_deg, reference_radius_au,
                           spin_axis, texture, cmap, norm, rotation_rad=0.0):
    """Render a fixed-view Earth with insolation change relative to today."""
    declination = np.deg2rad(declination_deg)
    reference_declination = np.deg2rad(reference_declination_deg)
    spin_axis = np.asarray(spin_axis, dtype=float)
    prime_meridian, east = earth_map_basis(spin_axis)
    view_latitude = np.deg2rad(40.0)
    camera = (np.cos(view_latitude) * prime_meridian
              + np.sin(view_latitude) * spin_axis)
    camera /= np.linalg.norm(camera)
    state = {
        "latitudes": latitudes_deg,
        "longitudes": longitudes_deg,
        "declination": declination,
        "reference_declination": reference_declination,
        "radius_au": radius_au,
        "reference_radius_au": reference_radius_au,
        "spin_axis": spin_axis,
        "prime_meridian": prime_meridian,
        "east": east,
        "texture": texture,
        "cmap": cmap,
        "norm": norm,
        "camera": camera,
    }
    ax._rotation_state = state
    ax._drag_start = None
    ax._camera_angles = (
        np.rad2deg(np.arctan2(camera[1], camera[0])),
        np.rad2deg(np.arcsin(np.clip(camera[2], -1.0, 1.0))),
    )
    if getattr(ax, "_surface_artist", None) is not None:
        ax._surface_artist.set_data(render_globe_image(state, rotation_rad))
        draw_pole_extensions_2d(ax, spin_axis)
        return
    ax._surface_artist = ax.imshow(
        render_globe_image(state, rotation_rad), extent=(-1.0, 1.0, -1.0, 1.0),
        origin="lower", interpolation="bilinear", zorder=1,
    )
    ax._surface_artist.set_animated(True)
    # Only the northern extension requires extra vertical space. The equal
    # aspect ratio preserves a circular globe in both window layouts.
    ax.set(xlim=(-1.08, 1.08), ylim=(-1.08, 1.48))
    ax.set_aspect("equal")
    ax.set_axis_off()
    draw_pole_extensions_2d(ax, spin_axis)
    ax.set_title(season, fontsize=11, y=0.945, pad=0, va="bottom")


def application_version():
    """Use installed metadata (also included by Nuitka), or a source checkout."""
    try:
        return version("milas")
    except PackageNotFoundError:
        project = Path(__file__).resolve().parents[2] / "pyproject.toml"
        if project.is_file():
            with project.open("rb") as stream:
                return tomllib.load(stream)["project"]["version"]
        return None


class MainWindow:
    def __init__(self, root):
        self.root = root
        release_version = application_version()
        label = f"{APP_SHORT_NAME} – {APP_FULL_NAME}"
        root.title(f"{label} (v{release_version})" if release_version else label)
        # Supply pre-resampled icons to avoid poor desktop downscaling.
        icon_dir = Path(__file__).parent / "assets"
        self._window_icons = tuple(
            tk.PhotoImage(master=root, file=str(icon_dir / filename))
            for filename in ("icon.png", *(f"icon-{size}.png" for size in WINDOW_ICON_SIZES))
        )
        root.iconphoto(True, *self._window_icons)
        root.configure(background=SIDEBAR_BG)
        platform_font = tkfont.nametofont("TkDefaultFont")
        # Keep the application font stable even if a user matplotlibrc or
        # system style changes Matplotlib's configured default family.
        matplotlib_font = font_manager.FontProperties(
            family="DejaVu Sans",
        ).get_name()
        sidebar_family = choose_sidebar_font_family(
            tkfont.families(root), matplotlib_font,
            platform_font.actual("family"),
        )
        self._sidebar_font_family = sidebar_family
        self._body_font = tkfont.Font(
            root, family=sidebar_family, size=10, weight="normal",
        )
        self._compact_font = tkfont.Font(
            root, family=sidebar_family, size=9, weight="bold",
        )
        self._parameter_font = tkfont.Font(
            root, family=sidebar_family, size=10, weight="bold",
        )
        self._button_font = tkfont.Font(
            root, family=sidebar_family, size=10, weight="bold",
        )
        self._sidebar_title_font = tkfont.Font(
            root, family=sidebar_family, size=16, weight="bold",
        )
        self._section_heading_font = tkfont.Font(
            root, family=sidebar_family, size=13, weight="bold",
        )
        self._note_heading_font = tkfont.Font(
            root, family=sidebar_family, size=12, weight="bold",
        )
        root.option_add("*Font", self._body_font)
        self._ttk_style = ttk.Style(root)
        for style_name in (
            ".", "TLabel", "TButton", "TScale", "TCheckbutton",
            "TRadiobutton", "TEntry", "TCombobox", "Treeview",
        ):
            self._ttk_style.configure(style_name, font=self._body_font)
        self._ttk_style.configure("Treeview.Heading", font=self._parameter_font)
        self._ttk_style.configure("TNotebook.Tab", font=self._button_font)
        self._ttk_style.configure("MiLaS.TButton", font=self._button_font)
        root.minsize(900, 600)
        rcParams.update({
            "font.family": [choose_plot_font_family(sidebar_family)],
            "text.color": TEXT_PRIMARY,
            "axes.labelcolor": TEXT_PRIMARY,
            "axes.titlecolor": TEXT_PRIMARY,
            "figure.facecolor": PANEL_BG,
            "figure.edgecolor": PANEL_BG,
            "axes.facecolor": PANEL_BG,
            "axes.edgecolor": TEXT_LIGHT,
            "axes.linewidth": 0.8,
            "grid.color": PANEL_BORDER,
            "grid.linestyle": "-",
            "grid.linewidth": 0.8,
            "legend.frameon": True,
            "legend.fancybox": True,
            "legend.framealpha": 0.8,
            "legend.facecolor": PANEL_ALT_BG,
            "legend.edgecolor": PANEL_BORDER,
            "lines.antialiased": True,
            "xtick.color": TEXT_PRIMARY,
            "ytick.color": TEXT_PRIMARY,
            "legend.labelcolor": TEXT_PRIMARY,
        })

        shell = tk.Frame(root, background=SIDEBAR_BG)
        shell.pack(fill="both", expand=True, padx=12, pady=12)
        self._shell = shell
        self._single_column_layout = True
        self._sidebar_window_id = None
        self._canvas_resizing = False
        self._responsive_after_id = None
        self._responsive_metric_stabilizer = StableLayoutMetrics()
        self._pending_plot_after_id = None
        self._plot_layout_key = None
        self._plotted_parameters = None
        self._plot_backgrounds = {}
        self._plot_regions = {}
        self._plot_steps = None
        self._plot_update_requested = False
        self._slider_update_suppression = 0
        self._space_pressed = False

        self.sidebar_scroll = VerticalScrollArea(
            shell, background=SIDEBAR_BG, width=SIDEBAR_WIDTH,
            title_font=self._sidebar_title_font,
        )
        self.sidebar_scroll.pack(side="left", fill="y")
        panel = self.sidebar_scroll.inner
        self.sidebar_panel = panel
        periods_box = tk.Frame(
            panel, background=PANEL_BG, highlightbackground=PANEL_BORDER,
            highlightthickness=1, bd=0,
        )
        periods_box.pack(fill="x", pady=(0, 4))
        periods_inner = tk.Frame(periods_box, background=PANEL_BG)
        periods_inner.pack(fill="x", padx=8, pady=6)
        for cycle, period in [
            ("Eccentricity (e)", "100,000 years"),
            ("Obliquity (ε)", "41,000 years"),
            ("Precession (γ)", "19,000–23,000 years"),
        ]:
            row = tk.Frame(periods_inner, background=PANEL_BG)
            row.pack(fill="x", pady=1)
            tk.Label(
                row, text=cycle, anchor="w", bg=PANEL_BG, fg=TEXT_PRIMARY,
                font=self._compact_font,
            ).pack(side="left")
            tk.Label(
                row, text=period, anchor="e", justify="right",
                bg=PANEL_BG, fg=TEXT_PRIMARY, font=self._compact_font,
            ).pack(side="right", fill="x", expand=True)

        reference_panel = self._parameter_panel(
            panel, "Reference (A)", REFERENCE_COLOR, REFERENCE_HEADER_BG,
        )
        self.reference_e_slider, self.reference_e_value = self._slider(
            reference_panel, "Eccentricity (e)", 10, 679,
            round(TODAY_ECCENTRICITY * 10000), "{:.4f}", 10000,
            accent=REFERENCE_COLOR,
        )
        self.reference_tilt_slider, self.reference_tilt_value = self._slider(
            reference_panel, "Obliquity (ε)", 2210, 2450,
            round(TODAY_OBLIQUITY_DEG * 100), "{:.2f}°", 100,
            accent=REFERENCE_COLOR,
        )
        self.reference_phase_slider, self.reference_phase_value = self._slider(
            reference_panel, "Precession (γ)", 0, 359,
            round(TODAY_WINTER_SOLSTICE_DEG), "{:.0f}°", 1,
            accent=REFERENCE_COLOR,
        )
        self._button(
            reference_panel, "Today", self.reset_reference_to_today,
        ).pack(fill="x", pady=(5, 0))

        comparison_panel = self._parameter_panel(
            panel, "Comparison (B)", COMPARISON_COLOR, COMPARISON_HEADER_BG,
        )
        self.e_slider, self.e_value = self._slider(
            comparison_panel, "Eccentricity (e)", 10, 679, 167, "{:.4f}", 10000,
            accent=COMPARISON_COLOR,
        )
        self.tilt_slider, self.tilt_value = self._slider(
            comparison_panel, "Obliquity (ε)", 2210, 2450, 2344, "{:.2f}°", 100,
            accent=COMPARISON_COLOR,
        )
        self.phase_slider, self.phase_value = self._slider(
            comparison_panel, "Precession (γ)", 0, 359, 347, "{:.0f}°", 1,
            accent=COMPARISON_COLOR,
        )
        self._button(
            comparison_panel, "Today", lambda: self.apply_preset("today"),
        ).pack(fill="x", pady=(5, 0))

        presets = tk.Frame(
            panel, background=PANEL_BG, highlightbackground=PANEL_BORDER,
            highlightthickness=1, bd=0,
        )
        presets.pack(fill="x", pady=(0, 4))
        preset_content = tk.Frame(presets, background=PANEL_BG)
        preset_content.pack(fill="x", padx=8, pady=6)
        tk.Label(
            preset_content, text="Quick Presets (Comparison)", anchor="w",
            bg=PANEL_BG, fg=TEXT_PRIMARY, font=self._parameter_font,
        ).pack(fill="x", pady=(0, 4))
        preset_grid = tk.Frame(preset_content, background=PANEL_BG)
        preset_grid.pack(fill="x")
        preset_buttons = []
        for name, key, description in [
            ("e min", "emin", "Minimum eccentricity"),
            ("e max", "emax", "Maximum eccentricity"),
            ("ε min", "tiltmin", "Minimum obliquity"),
            ("ε max", "tiltmax", "Maximum obliquity"),
            ("γ + 180°", "opposite", "Opposite precession phase"),
        ]:
            button = self._button(
                preset_grid, name, lambda preset=key: self.apply_preset(preset),
            )
            self._attach_button_tooltip(button.winfo_children()[0], description)
            preset_buttons.append(button)

        preset_columns = None

        def arrange_presets(event=None):
            nonlocal preset_columns
            width = event.width if event is not None else 0
            # Keep all buttons in a single row only if each label fits.
            min_button_width = max(
                self._button_font.measure(name) for name in
                ("e min", "e max", "ε min", "ε max", "γ + 180°")
            ) + 24
            columns = 5 if width >= 5 * min_button_width else 2
            if columns == preset_columns:
                return
            preset_columns = columns
            for col in range(5):
                preset_grid.columnconfigure(
                    col, weight=int(col < columns), uniform="preset" if col < columns else "",
                )
            for i, button in enumerate(preset_buttons):
                button.grid(
                    row=i // columns, column=i % columns,
                    columnspan=2 if columns == 2 and i == 4 else 1,
                    sticky="ew", padx=2, pady=2,
                )

        arrange_presets()
        preset_grid.bind("<Configure>", arrange_presets, add="+")

        model_note_box = tk.Frame(panel, background=PANEL_BG)
        model_note_box.pack(fill="x", pady=(10, 2))
        self._model_note_heading = tk.Label(
            model_note_box, text="Model note", anchor="w",
            bg=PANEL_BG, fg=TEXT_LIGHT,
            font=self._note_heading_font,
        )
        self._model_note_heading.pack(fill="x")
        self.summary = tk.Label(
            model_note_box, text="", anchor="w", justify="left", wraplength=200,
            bg=PANEL_BG, fg=TEXT_LIGHT, font=self._body_font,
        )
        self.summary.pack(fill="x", pady=(2, 0))
        controls_box = tk.Frame(panel, background=PANEL_BG)
        controls_box.pack(fill="x", pady=(4, 2))
        self._controls_heading = tk.Label(
            controls_box, text="Controls", anchor="w",
            bg=PANEL_BG, fg=TEXT_LIGHT,
            font=self._note_heading_font,
        )
        self._controls_heading.pack(fill="x")
        self.rotation_status = tk.Label(
            controls_box, text="Pause/resume Earth rotation with SPACE.",
            anchor="w", justify="left", wraplength=200,
            bg=PANEL_BG, fg=TEXT_LIGHT, font=self._body_font,
        )
        self.rotation_status.pack(fill="x", pady=(2, 0))
        model_note_box.bind(
            "<Configure>", self._update_model_note_wraplength, add="+",
        )
        controls_box.bind(
            "<Configure>", self._update_controls_wraplength, add="+",
        )

        self.visualization_scroll = tk.Frame(shell, background=SIDEBAR_BG)
        self.visualization_scroll.pack(
            side="left", fill="both", expand=True, padx=(12, 0),
        )
        self.visualization_canvas = tk.Canvas(
            self.visualization_scroll, background=SIDEBAR_BG, borderwidth=0,
            highlightthickness=0,
        )
        self.visualization_scrollbar = create_vertical_scrollbar(
            self.visualization_scroll, self.visualization_canvas.yview,
        )
        self.visualization_canvas.configure(
            yscrollcommand=self._visualization_scroll_changed,
        )
        self.visualization_canvas.grid(row=0, column=0, sticky="nsew")
        self.visualization_scroll.rowconfigure(0, weight=1)
        self.visualization_scroll.columnconfigure(0, weight=1)

        self.canvas = DashboardCanvas(
            Figure(
                figsize=(STACKED_CANVAS_SIZE[0] / 100,
                         STACKED_CANVAS_SIZE[1] / 100),
                dpi=100, constrained_layout=True,
            ),
            master=self.visualization_canvas,
        )
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.configure(
            width=STACKED_CANVAS_SIZE[0], height=STACKED_CANVAS_SIZE[1],
            borderwidth=0, highlightthickness=0,
        )
        self._bind_visualization_wheel_events()
        self._canvas_window_id = self.visualization_canvas.create_window(
            (0, 0), window=self.canvas_widget, anchor="n",
        )
        self.visualization_canvas.bind(
            "<Configure>", self._resize_visualization_canvas, add="+",
        )

        self.earth_texture = np.asarray(
            mpl_image.imread(Path(__file__).parent / "assets" / "earth.jpg"),
            dtype=np.float32,
        )
        if self.earth_texture.max() > 1.0:
            self.earth_texture *= 1.0 / 255.0
        self._orbit_sun_image = orbit_body_image()
        self._orbit_earth_images = tuple(
            orbit_body_image(self.earth_texture, color)
            for color in (REFERENCE_COLOR, COMPARISON_COLOR)
        )
        self.globe_axes = []
        self._globe_backgrounds = {}
        self._tooltip_text = ""
        self._tooltip_window = None
        self._orbit_hover = None
        self._rotation_phase = 0.0
        self._last_rotation_time = time.perf_counter()
        self._calendar_date = date.today()
        self._initial_plot_created = False
        self._rotation_timer = RepeatingTimer(root, 16, self._advance_rotation)
        self._calendar_timer = RepeatingTimer(root, 60_000, self._refresh_calendar_orbit)
        self.canvas.mpl_connect("button_press_event", self._globe_press)
        self.canvas.mpl_connect("motion_notify_event", self._globe_motion)
        self.canvas.mpl_connect("button_release_event", self._globe_release)
        self.canvas.mpl_connect("draw_event", self._cache_globe_backgrounds)
        self.canvas.mpl_connect("draw_event", self._cache_plot_backgrounds)
        self.canvas.mpl_connect("motion_notify_event", self._plot_hover)
        self.canvas.mpl_connect("figure_leave_event", self._hide_tooltip)

        root.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        root.bind_all("<Button-4>", self._on_mousewheel, add="+")
        root.bind_all("<Button-5>", self._on_mousewheel, add="+")
        root.bind_all("<KeyPress-space>", self._space_key_down, add="+")
        root.bind_all("<KeyRelease-space>", self._space_key_up, add="+")
        root.bind("<Configure>", self._on_window_configure, add="+")
        root.protocol("WM_DELETE_WINDOW", self._close)

        self._set_stacked_minimum_window_width()
        initial_height = startup_window_height(root.winfo_screenheight())
        root.minsize(self._minimum_window_width, min(600, initial_height))
        root.geometry(f"{self._minimum_window_width}x{initial_height}")
        root.after_idle(self._initial_draw)

    def _button(self, parent, text, command):
        button_height = self._button_font.metrics("linespace") + 4
        border = tk.Frame(
            parent, bg=BUTTON_BORDER, bd=0, highlightthickness=0,
            height=button_height,
        )
        border.pack_propagate(False)
        button = tk.Canvas(
            border, bg=BUTTON_STATE_COLORS["normal"][0], bd=0,
            highlightthickness=0, takefocus=True,
        )
        button.pack(fill="both", expand=True, padx=1, pady=1)
        label = button.create_text(
            0, 0, text=text, font=self._button_font,
            fill=BUTTON_STATE_COLORS["normal"][1], anchor="center",
        )

        def center_label(_event=None):
            button.coords(
                label, button.winfo_width() / 2, button.winfo_height() / 2,
            )

        button.bind("<Configure>", center_label, add="+")
        pointer_focus = [False]
        pointer_inside = [False]
        pointer_pressed = [False]
        keyboard_pressed = [False]
        visual_state = ["normal"]
        keyboard_focus = [False]

        def set_visual_state(state):
            visual_state[0] = state
            background, foreground = BUTTON_STATE_COLORS[state]
            if state == "hover":
                border_color = BUTTON_HOVER_BORDER
            elif keyboard_focus[0]:
                border_color = BUTTON_FOCUS
            else:
                border_color = BUTTON_BORDER
            button.configure(bg=background)
            button.itemconfigure(label, fill=foreground)
            border.configure(bg=border_color)

        def restore_pointer_state():
            set_visual_state("hover" if pointer_inside[0] else "normal")

        def on_enter(_event):
            pointer_inside[0] = True
            if not pointer_pressed[0] and not keyboard_pressed[0]:
                set_visual_state("hover")

        def on_leave(_event):
            pointer_inside[0] = False
            if not pointer_pressed[0] and not keyboard_pressed[0]:
                restore_pointer_state()

        def on_press(_event):
            pointer_pressed[0] = True
            # Tk restores the last focused widget on window activation.
            # Keep its mouse origin until focus actually moves elsewhere.
            pointer_focus[0] = True
            keyboard_focus[0] = False
            button.focus_set()
            button.grab_set()
            set_visual_state("pressed")

        def on_release(event):
            pointer_pressed[0] = False
            try:
                button.grab_release()
            except tk.TclError:
                pass
            inside = (
                0 <= event.x < button.winfo_width()
                and 0 <= event.y < button.winfo_height()
            )
            restore_pointer_state()
            if inside:
                button.after_idle(command)

        def on_key_press(_event):
            pointer_focus[0] = False
            keyboard_focus[0] = True
            keyboard_pressed[0] = True
            set_visual_state("pressed")

        def on_key_release(_event):
            if keyboard_pressed[0]:
                keyboard_pressed[0] = False
                restore_pointer_state()
                button.after_idle(command)

        def on_focus_in(_event):
            keyboard_focus[0] = not pointer_focus[0]
            if not keyboard_focus[0]:
                border_color = (
                    BUTTON_HOVER_BORDER if visual_state[0] == "hover"
                    else BUTTON_BORDER
                )
            else:
                border_color = BUTTON_FOCUS
            border.configure(bg=border_color)

        def forget_pointer_focus_if_moved():
            # An application switch generates FocusOut without changing
            # the toplevel's remembered focus widget.
            if button.winfo_exists() and button.focus_lastfor() is not button:
                pointer_focus[0] = False

        def on_focus_out(_event):
            keyboard_focus[0] = False
            button.after_idle(forget_pointer_focus_if_moved)
            border_color = (
                BUTTON_HOVER_BORDER if visual_state[0] == "hover"
                else BUTTON_BORDER
            )
            border.configure(bg=border_color)

        button.bind("<Enter>", on_enter, add="+")
        button.bind("<Leave>", on_leave, add="+")
        button.bind("<ButtonPress-1>", on_press, add="+")
        button.bind("<ButtonRelease-1>", on_release, add="+")
        # SPACE is reserved for the global Earth-rotation shortcut. Binding it
        # here as well would press and activate the focused sidebar button
        # before the toplevel's bind_all handler toggles rotation.
        button.bind("<KeyPress-Return>", on_key_press, add="+")
        button.bind("<KeyRelease-Return>", on_key_release, add="+")
        button.bind("<KeyPress-KP_Enter>", on_key_press, add="+")
        button.bind("<KeyRelease-KP_Enter>", on_key_release, add="+")
        button.bind("<FocusIn>", on_focus_in, add="+")
        button.bind("<FocusOut>", on_focus_out, add="+")
        return border

    def _attach_button_tooltip(self, button, description):
        pending = None
        popup = None
        validation = None

        def hide(_event=None):
            nonlocal pending, popup, validation
            if pending is not None:
                button.after_cancel(pending)
                pending = None
            if validation is not None:
                button.after_cancel(validation)
                validation = None
            if popup is not None:
                window, popup = popup, None
                window.destroy()

        def active_hover():
            if not button.winfo_ismapped():
                return False
            focused = self.root.focus_displayof()
            if focused is None or focused.winfo_toplevel() is not self.root:
                return False
            # A delayed Enter is not proof that the pointer is still over
            # the button (e.g. after a grab, scroll or window switch).
            return button.winfo_containing(*button.winfo_pointerxy()) is button

        def anchor():
            return (button.winfo_rootx(), button.winfo_rooty(),
                    button.winfo_width(), button.winfo_height())

        def validate(position):
            nonlocal validation
            validation = None
            # Scrolling an ancestor canvas can move a button without a
            # Configure event on the button itself.
            if not active_hover() or anchor() != position:
                hide()
            elif popup is not None:
                validation = button.after(100, lambda: validate(position))

        def show(position):
            nonlocal pending, popup, validation
            pending = None
            if not active_hover() or anchor() != position:
                return
            window = popup = tk.Toplevel(self.root)
            window.withdraw()
            window.wm_overrideredirect(True)
            tk.Label(
                window, text=description, background=PANEL_HEADER_BG,
                foreground=TEXT_PRIMARY, font=self._body_font,
                relief="solid", borderwidth=1, padx=6, pady=4,
            ).pack()
            window.update_idletasks()
            # Geometry/focus events during idle processing may have hidden it.
            if popup is not window:
                return
            if not active_hover() or anchor() != position:
                hide()
                return
            position_tooltip(window, self.root, position[0],
                             position[1] + position[3] + 4,
                             above=position[1] - 4)
            window.deiconify()
            validation = button.after(100, lambda: validate(position))

        def schedule(_event):
            nonlocal pending
            hide()
            if active_hover():
                position = anchor()
                pending = button.after(500, lambda: show(position))

        def hide_on_window_event(event):
            # Toplevel bindtags also receive events from descendant widgets.
            # Focus changes within MiLaS do not end a genuine hover.
            if event.widget is self.root and not active_hover():
                hide()

        # Keyboard focus and clicking must never schedule a hover tooltip.
        button.bind("<Enter>", schedule, add="+")
        for sequence in ("<Leave>", "<ButtonPress-1>", "<Unmap>", "<Destroy>"):
            button.bind(sequence, hide, add="+")
        self.root.bind("<FocusOut>", hide_on_window_event, add="+")

    def _parameter_panel(self, parent, heading, accent, header_background):
        outer = tk.Frame(
            parent, background=PANEL_BG, highlightbackground=PANEL_BORDER,
            highlightthickness=1, bd=0,
        )
        outer.pack(fill="x", pady=(0, 4))
        tk.Frame(outer, background=accent, width=3).pack(side="left", fill="y")
        content = tk.Frame(outer, background=PANEL_BG)
        content.pack(side="left", fill="both", expand=True, padx=8, pady=6)
        heading_label = tk.Label(
            content, text=heading, anchor="w", justify="left",
            bg=header_background, fg=TEXT_PRIMARY, padx=5, pady=2,
            font=self._section_heading_font, wraplength=190,
        )
        heading_label.pack(fill="x", pady=(0, 3))
        content.bind(
            "<Configure>",
            lambda event, label=heading_label: label.configure(
                wraplength=max(1, event.width - 12),
            ),
            add="+",
        )
        return content

    def _slider(self, parent, label, minimum, maximum, value, fmt, scale, *, accent):
        row = tk.Frame(parent, background=parent.cget("background"))
        row.pack(fill="x", pady=(3, 0))
        label_width = max(self._parameter_font.measure(text) for text in (
            "Eccentricity (e)", "Obliquity (ε)", "Precession (γ)",
        )) + 10
        value_width = max(self._parameter_font.measure(text) for text in (
            "0.0679", "24.50°", "359°",
        )) + 4
        row.columnconfigure(0, minsize=label_width)
        row.columnconfigure(1, minsize=value_width)
        row.columnconfigure(2, weight=1)
        name = tk.Label(
            row, text=label, anchor="w", bg=parent.cget("background"),
            fg=TEXT_PRIMARY, font=self._parameter_font,
        )
        number = tk.Label(
            row, text=fmt.format(value / scale), anchor="e",
            bg=parent.cget("background"), fg=TEXT_PRIMARY,
            font=self._parameter_font,
        )
        name.grid(row=0, column=0, sticky="w")
        number.grid(row=0, column=1, sticky="e")
        variable = tk.IntVar(master=self.root, value=value)
        slider = ParameterSlider(
            row, variable, minimum, maximum,
            background=parent.cget("background"), accent=accent,
        )
        slider.grid(row=0, column=2, sticky="ew", padx=(3, 0))

        def fit_row(event):
            # Keep controls usable with large system fonts or a visible scrollbar.
            compact = event.width >= label_width + value_width + 75
            if compact:
                slider.grid_configure(row=0, column=2, columnspan=1)
            else:
                slider.grid_configure(row=1, column=0, columnspan=3)

        row.bind("<Configure>", fit_row, add="+")

        def update_display(*_args):
            try:
                current = int(variable.get())
            except (tk.TclError, ValueError):
                return
            number.configure(text=fmt.format(current / scale))
            if not self._slider_update_suppression:
                self._schedule_plot_update()
        variable.trace_add("write", update_display)
        slider.bind("<<ParameterSliderReleased>>", self._on_slider_released, add="+")
        return slider, number

    def _visualization_scroll_changed(self, first, last):
        self.visualization_scrollbar.set(first, last)
        needs_scrollbar = self._visualization_has_overflow()
        if needs_scrollbar and not self.visualization_scrollbar.winfo_ismapped():
            self.visualization_scrollbar.grid(row=0, column=1, sticky="ns")
            self.visualization_canvas.after_idle(self._resize_visualization_canvas)
        elif not needs_scrollbar and self.visualization_scrollbar.winfo_ismapped():
            self.visualization_scrollbar.grid_remove()
            self.visualization_canvas.after_idle(self._resize_visualization_canvas)

    def _resize_visualization_canvas(self, _event=None):
        if not hasattr(self, "canvas_widget"):
            return
        view_width = max(1, self.visualization_canvas.winfo_width())
        view_height = max(1, self.visualization_canvas.winfo_height())
        size = STACKED_CANVAS_SIZE if self._single_column_layout else WIDE_CANVAS_SIZE
        self.canvas_widget.configure(width=size[0], height=size[1])
        x = max(view_width, size[0]) // 2
        self.visualization_canvas.coords(self._canvas_window_id, x, 0)
        if self._sidebar_window_id is not None:
            self.visualization_canvas.coords(
                self._sidebar_window_id, x - size[0] // 2, 0,
            )
        self.visualization_canvas.configure(
            scrollregion=(0, 0, max(view_width, size[0]), size[1]),
        )
        self._visualization_view_height = view_height

    def _visualization_has_overflow(self):
        """Ignore at most one pixel of scroll-region rounding at the viewport edge."""
        region = self.visualization_canvas.cget("scrollregion")
        try:
            x1, y1, x2, y2 = map(float, region.split())
        except (AttributeError, TypeError, ValueError):
            try:
                x1, y1, x2, y2 = map(float, region)
            except (TypeError, ValueError):
                return False
        del x1, x2
        viewport_height = self.visualization_canvas.winfo_height()
        return y2 - y1 > viewport_height + 1

    def _bind_visualization_wheel_events(self):
        """Intercept wheels before Tk, Matplotlib, or global bindings run."""
        sequences = ("<MouseWheel>", "<Button-4>", "<Button-5>")
        widgets = (self.visualization_canvas, self.canvas_widget)
        tag = f"MiLaSVisualizationWheelGuard{id(self)}"
        widgets[0].bind_class(
            tag, sequences[0], self._on_visualization_mousewheel,
        )
        for sequence in sequences[1:]:
            widgets[0].bind_class(
                tag, sequence, self._on_visualization_mousewheel,
            )
        for widget in widgets:
            bindtags = widget.bindtags()
            if tag not in bindtags:
                widget.bindtags((tag, *bindtags))

    def _on_visualization_mousewheel(self, event):
        # This widget-level binding runs before Matplotlib/Tk class bindings.
        # Break immediately when the canvas has no meaningful vertical range.
        if not self._visualization_has_overflow():
            return "break"
        return self._on_mousewheel(event)

    def _on_window_configure(self, event):
        if event.widget is not self.root:
            return
        self._canvas_resizing = True
        # Keep valid backgrounds for activation and unchanged geometry.
        # Drawing is suspended until the layout is stable.
        if self._responsive_after_id is not None:
            try:
                self.root.after_cancel(self._responsive_after_id)
            except tk.TclError:
                pass
        # Tk can report child geometry from before a Windows activation/DPI
        # update. Treat Configure as a request to recheck, not as evidence that
        # the visualization host itself became narrower.
        self._responsive_metric_stabilizer.reset()
        self._responsive_after_id = self.root.after(
            140, self._confirm_responsive_layout,
        )

    def _read_responsive_metrics(self):
        scrollbar_mapped = self.visualization_scrollbar.winfo_ismapped()
        return (
            self.root.winfo_width(),
            self.root.winfo_height(),
            self.visualization_canvas.winfo_width(),
            self.visualization_canvas.winfo_height(),
            float(self.root.tk.call("tk", "scaling")),
            str(self.root.state()),
            scrollbar_mapped,
            self.visualization_scrollbar.winfo_width() if scrollbar_mapped else 0,
        )

    def _confirm_responsive_layout(self):
        self._responsive_after_id = None
        metrics = self._read_responsive_metrics()
        if not self._responsive_metric_stabilizer.observe(metrics):
            self._responsive_after_id = self.root.after(
                90, self._confirm_responsive_layout,
            )
            return
        self._apply_responsive_layout(metrics=metrics)

    def _initial_draw(self):
        if self._initial_plot_created:
            return
        self._initial_plot_created = True
        self._apply_responsive_layout(initial=True)
        self.update_plot()
        self._rotation_timer.start()
        self._calendar_timer.start()

    def _apply_responsive_layout(self, initial=False, metrics=None):
        self._responsive_after_id = None
        if metrics is None:
            self.root.update_idletasks()
            metrics = self._read_responsive_metrics()
        # Use the top-level client width minus MiLaS's fixed sidebar and gaps.
        # This equals canvas width plus its optional scrollbar, while avoiding
        # a stale narrow child-canvas measurement during monitor activation.
        available_width = usable_visualization_width(metrics[0])
        narrow = uses_stacked_layout(available_width)
        if not initial and narrow == self._single_column_layout:
            # Activation/configure notifications with unchanged usable width
            # must not resize the figure or rebuild its axes.
            self._canvas_resizing = False
            if not self._plot_backgrounds or not self._globe_backgrounds:
                self.canvas.draw_idle()
            return
        self._single_column_layout = narrow
        self._layout_sidebar(narrow)
        size = STACKED_CANVAS_SIZE if narrow else WIDE_CANVAS_SIZE
        self.canvas.figure.set_size_inches(
            size[0] / self.canvas.figure.dpi,
            size[1] / self.canvas.figure.dpi,
            forward=False,
        )
        self._resize_visualization_canvas()
        if self._initial_plot_created and not initial:
            self.update_plot(request_draw=False)
        self._globe_backgrounds.clear()
        self._canvas_resizing = False
        self.canvas.draw_idle()

    def _layout_sidebar(self, narrow):
        """Place the same Tk controls in the upper-left dashboard cell or beside the stack."""
        if narrow:
            if self._sidebar_window_id is not None:
                self.visualization_canvas.delete(self._sidebar_window_id)
                self._sidebar_window_id = None
            self.sidebar_scroll.configure(width=SIDEBAR_WIDTH)
            self.sidebar_scroll.pack(side="left", fill="y", before=self.visualization_scroll)
            self.visualization_scroll.pack_configure(padx=(12, 0))
        else:
            self.sidebar_scroll.pack_forget()
            self.visualization_scroll.pack_configure(padx=0)
            if self._sidebar_window_id is None:
                self._sidebar_window_id = self.visualization_canvas.create_window(
                    (0, 0), window=self.sidebar_scroll, anchor="nw",
                    width=DASHBOARD_SIDEBAR_WIDTH,
                    height=sum(DASHBOARD_ROW_HEIGHTS[:2]) + DASHBOARD_GAP,
                )
            self.sidebar_scroll.lift(self.visualization_scroll)
        self.visualization_canvas.yview_moveto(0)

    def _set_stacked_minimum_window_width(self):
        """Compute a window width that keeps a stacked panel fully visible."""
        self.root.update_idletasks()
        scrollbar_width = max(15, self.visualization_scrollbar.winfo_reqwidth())
        self._minimum_window_width = max(
            900,
            SIDEBAR_WIDTH + STACKED_CANVAS_SIZE[0] + 24 + 12 + scrollbar_width,
        )
        return self._minimum_window_width

    def _schedule_plot_update(self, *, final=False):
        # Leave time for input and animation between complete preview frames.
        # A release prioritizes the final value rather than waiting for the timer.
        if final:
            self._cancel_scheduled_plot_update()
        self._plot_update_requested = True
        if self._pending_plot_after_id is None and self._plot_steps is None:
            self._pending_plot_after_id = self.root.after(
                1 if final else 80, self._run_scheduled_plot_update,
            )

    def _update_model_note_wraplength(self, event):
        wraplength = max(1, event.width - 4)
        self._model_note_heading.configure(wraplength=wraplength)
        self.summary.configure(wraplength=wraplength)

    def _update_controls_wraplength(self, event):
        wraplength = max(1, event.width - 4)
        self._controls_heading.configure(wraplength=wraplength)
        self.rotation_status.configure(wraplength=wraplength)

    def _cancel_scheduled_plot_update(self):
        if self._pending_plot_after_id is not None:
            try:
                self.root.after_cancel(self._pending_plot_after_id)
            except tk.TclError:
                pass
            self._pending_plot_after_id = None
        if self._plot_steps is not None:
            self._plot_steps.close()
            self._plot_steps = None
        self._plot_update_requested = False

    def _run_scheduled_plot_update(self):
        self._pending_plot_after_id = None
        if self._canvas_resizing:
            self._pending_plot_after_id = self.root.after(40, self._run_scheduled_plot_update)
            return
        if self._plot_steps is None:
            self._plot_update_requested = False
            self._plot_steps = self._update_plot_steps(cooperative=True)
        try:
            next(self._plot_steps)
        except StopIteration:
            self._plot_steps = None
            if self._plot_update_requested:
                self._schedule_plot_update()
        else:
            # Return to Tk between panels; never call update() recursively.
            self._pending_plot_after_id = self.root.after(5, self._run_scheduled_plot_update)

    def _toggle_rotation(self):
        if self._rotation_timer.isActive():
            self._rotation_timer.stop()
        else:
            self._last_rotation_time = time.perf_counter()
            self._rotation_timer.start()

    def _space_key_down(self, _event):
        if not self._space_pressed:
            self._space_pressed = True
            self._toggle_rotation()
        return "break"

    def _space_key_up(self, _event):
        self._space_pressed = False
        return "break"

    def _slider_drag_active(self):
        return any(slider._dragging for slider in (
            self.e_slider, self.tilt_slider, self.phase_slider,
            self.reference_e_slider, self.reference_tilt_slider,
            self.reference_phase_slider,
        ))

    def _on_slider_released(self, _event):
        self._last_rotation_time = time.perf_counter()
        self._schedule_plot_update(final=True)

    def _advance_rotation(self):
        now = time.perf_counter()
        elapsed = min(now - self._last_rotation_time, 0.1)
        self._last_rotation_time = now
        # Suspend only animation work, not the user's SPACE pause setting.
        # Parameter previews still redraw both globes at the frozen phase.
        if self._slider_drag_active():
            return
        self._rotation_phase = (
            self._rotation_phase + np.deg2rad(12.0 * elapsed)
        ) % (2 * np.pi)
        if self._canvas_resizing or not self.globe_axes:
            return
        for ax in self.globe_axes:
            state = ax._rotation_state
            ax._surface_artist.set_data(render_globe_image(state, self._rotation_phase))
        if self._globe_backgrounds:
            self._blit_globes()
        else:
            self.canvas.draw_idle()

    def _refresh_calendar_orbit(self):
        current_date = date.today()
        if current_date != self._calendar_date:
            self._calendar_date = current_date
            self.update_plot()

    def _cache_globe_backgrounds(self, _event):
        # DashboardCanvas excluded the globe images from this full draw.
        # Capture clean backgrounds and complete the buffer before Tk displays it.
        self._globe_backgrounds = {
            ax: self.canvas.copy_from_bbox(ax.bbox) for ax in self.globe_axes
        }
        self._draw_globes(self.globe_axes)

    def _draw_globes(self, axes):
        for ax in axes:
            background = self._globe_backgrounds.get(ax)
            if background is None:
                continue
            self.canvas.restore_region(background)
            ax._surface_artist.set_visible(True)
            ax.draw_artist(ax._surface_artist)
            if ax._earth_outline is not None:
                ax.draw_artist(ax._earth_outline)
            for artist in ax._pole_axis_artists:
                ax.draw_artist(artist)

    def _blit_globes(self):
        if self._canvas_resizing or not self._globe_backgrounds:
            return
        axes = [ax for ax in self.globe_axes if ax in self._globe_backgrounds]
        if axes:
            self._draw_globes(axes)
            self.canvas.blit(Bbox.union([ax.bbox for ax in axes]))

    def _globe_press(self, event):
        if event.inaxes not in self.globe_axes or event.button != 1:
            return
        event.inaxes._drag_start = (event.x, event.y, *event.inaxes._camera_angles)

    def _globe_motion(self, event):
        ax = event.inaxes
        if ax not in self.globe_axes or getattr(ax, "_drag_start", None) is None:
            return
        start_x, start_y, start_azimuth, start_elevation = ax._drag_start
        azimuth = start_azimuth - (event.x - start_x) * 0.5
        elevation = np.clip(start_elevation + (event.y - start_y) * 0.5, -85, 85)
        azimuth_rad, elevation_rad = np.deg2rad([azimuth, elevation])
        camera = np.array([
            np.cos(elevation_rad) * np.cos(azimuth_rad),
            np.cos(elevation_rad) * np.sin(azimuth_rad),
            np.sin(elevation_rad),
        ])
        for globe_ax in self.globe_axes:
            globe_ax._rotation_state["camera"] = camera.copy()
            globe_ax._camera_angles = (azimuth, elevation)
            globe_ax._surface_artist.set_data(
                render_globe_image(globe_ax._rotation_state, self._rotation_phase)
            )
            draw_pole_extensions_2d(globe_ax, globe_ax._rotation_state["spin_axis"])
        if self._canvas_resizing:
            return
        if self._globe_backgrounds:
            self._blit_globes()
        else:
            self.canvas.draw_idle()

    def _globe_release(self, _event):
        for globe_ax in self.globe_axes:
            globe_ax._drag_start = None

    def _plot_hover(self, event):
        if event.x is None or event.y is None or self._canvas_resizing:
            self._hide_tooltip()
            return
        renderer = self.canvas.get_renderer()
        text = ""
        if self._orbit_hover is not None:
            ax, points, labels = self._orbit_hover
            text = orbit_event_tooltip(ax, points, labels, event.x, event.y, renderer)
        if text == self._tooltip_text:
            return
        self._hide_tooltip()
        if text:
            self._show_plot_tooltip(text)

    def _show_plot_tooltip(self, text):
        self._tooltip_text = text
        self._tooltip_window = tk.Toplevel(self.root)
        self._tooltip_window.withdraw()
        self._tooltip_window.wm_overrideredirect(True)
        self._tooltip_window.configure(background=PANEL_HEADER_BG)
        tk.Label(
            self._tooltip_window, text=text,
            background=PANEL_HEADER_BG, foreground=TEXT_PRIMARY,
            font=self._body_font,
            relief="solid", borderwidth=1, padx=6, pady=4,
            wraplength=320, justify="left",
        ).pack()
        self._tooltip_window.update_idletasks()
        x = self.root.winfo_pointerx()
        y = self.root.winfo_pointery()
        if x + 12 + self._tooltip_window.winfo_reqwidth() > (
            self.root.winfo_rootx() + self.root.winfo_width()
        ):
            x -= self._tooltip_window.winfo_reqwidth() + 24
        position_tooltip(self._tooltip_window, self.root, x + 12, y + 12,
                         above=y - 12)
        self._tooltip_window.deiconify()

    def _hide_tooltip(self, _event=None):
        if getattr(self, "_tooltip_window", None) is not None:
            self._tooltip_window.destroy()
            self._tooltip_window = None
        self._tooltip_text = ""

    def _on_mousewheel(self, event):
        x, y = event.x_root, event.y_root
        sidebar_bounds = (
            self.sidebar_scroll.winfo_rootx(), self.sidebar_scroll.winfo_rooty(),
            self.sidebar_scroll.winfo_width(), self.sidebar_scroll.winfo_height(),
        )
        visualization_bounds = (
            self.visualization_scroll.winfo_rootx(), self.visualization_scroll.winfo_rooty(),
            self.visualization_scroll.winfo_width(), self.visualization_scroll.winfo_height(),
        )
        def contains(bounds):
            left, top, width, height = bounds
            return left <= x < left + width and top <= y < top + height
        if contains(sidebar_bounds):
            target = self.sidebar_scroll
        elif contains(visualization_bounds):
            if not self._visualization_has_overflow():
                return "break"
            target = self.visualization_canvas
        else:
            return None
        if getattr(event, "num", None) == 4:
            units = -3
        elif getattr(event, "num", None) == 5:
            units = 3
        else:
            units = -int(event.delta / 120) * 3
        if units:
            self._hide_tooltip()
            if target is self.sidebar_scroll:
                target.scroll(units)
            else:
                target.yview_scroll(units, "units")
        return "break"

    def _close(self):
        self._cancel_scheduled_plot_update()
        self._rotation_timer.stop()
        self._calendar_timer.stop()
        self.root.destroy()

    def reset_reference_to_today(self):
        self._slider_update_suppression += 1
        try:
            self.reference_e_slider.setValue(round(TODAY_ECCENTRICITY * 10000))
            self.reference_tilt_slider.setValue(round(TODAY_OBLIQUITY_DEG * 100))
            self.reference_phase_slider.setValue(round(TODAY_WINTER_SOLSTICE_DEG))
        finally:
            self._slider_update_suppression -= 1
        self.reference_e_value.configure(
            text=f"{self.reference_e_slider.value() / 10000:.4f}"
        )
        self.reference_tilt_value.configure(
            text=f"{self.reference_tilt_slider.value() / 100:.2f}°"
        )
        self.reference_phase_value.configure(
            text=f"{self.reference_phase_slider.value():.0f}°"
        )
        self.update_plot()

    def apply_preset(self, preset):
        e = self.e_slider.value() / 10000
        tilt = self.tilt_slider.value() / 100
        phase = self.phase_slider.value()
        e, tilt, phase = quick_compare_values(preset, e, tilt, phase)
        self._slider_update_suppression += 1
        try:
            self.e_slider.setValue(round(e * 10000))
            self.tilt_slider.setValue(round(tilt * 100))
            self.phase_slider.setValue(round(phase) % 360)
        finally:
            self._slider_update_suppression -= 1
        self.update_plot()

    def _on_mousewheel_compat(self, event):
        return self._on_mousewheel(event)

    def _on_window_close(self):
        self._close()

    def _create_plot_grid(self, fig, single_column):
        """Create fixed-pixel 2×2 or 1×4 panel cells."""
        if single_column:
            orbit, globes, annual, comparison = STACKED_PANEL_HEIGHTS
            gap = STACKED_PANEL_GAP
            grid = fig.add_gridspec(
                7, 1,
                height_ratios=(orbit, gap, globes, gap, annual, gap, comparison),
                hspace=0, left=0, right=1, bottom=0, top=1,
            )
            return grid[2, 0], grid[0, 0], grid[6, 0], grid[4, 0]

        # Separate top and bottom column proportions, with explicit gutters.
        top, middle, bottom = DASHBOARD_ROW_HEIGHTS
        grid = fig.add_gridspec(
            5, 1, height_ratios=(top, DASHBOARD_GAP, middle, DASHBOARD_GAP, bottom),
            hspace=0, left=0, right=1, bottom=0, top=1,
        )
        upper_widths = (DASHBOARD_SIDEBAR_WIDTH, DASHBOARD_GAP,
                        WIDE_CANVAS_SIZE[0] - DASHBOARD_SIDEBAR_WIDTH - DASHBOARD_GAP)
        orbit_cell = grid[0, 0].subgridspec(1, 3, width_ratios=upper_widths, wspace=0)[0, 2]
        globe_cell = grid[2, 0].subgridspec(1, 3, width_ratios=upper_widths, wspace=0)[0, 2]
        bottom_grid = grid[4, 0].subgridspec(
            1, 3, width_ratios=(1000, DASHBOARD_GAP, 864), wspace=0,
        )
        return globe_cell, orbit_cell, bottom_grid[0, 0], bottom_grid[0, 2]

    @staticmethod
    def _add_dashboard_panels(fig, cells, *, full_width=False):
        """Draw rounded panels and header bands inside the figure edges."""
        labels = (
            "Insolation Differences", "Earth’s Orbit",
            "Orbital Comparison", "Annual Mean Insolation",
        )
        width, height = fig.bbox.width, fig.bbox.height
        # Work in display pixels so the radius is identical on both axes,
        # regardless of the aspect ratio of the figure or window layout.
        panels, titles = [], []
        for cell, label in zip(cells, labels):
            bounds = cell.get_position(fig)
            x0, x1 = (0, width) if full_width else (bounds.x0 * width, bounds.x1 * width)
            # Keep the entire stroke inside the raster canvas, including on
            # the outermost right and bottom edges.
            left, right = x0 + PANEL_EDGE_INSET, x1 - PANEL_EDGE_INSET
            bottom = bounds.y0 * height + PANEL_EDGE_INSET
            top = bounds.y1 * height - PANEL_EDGE_INSET
            shape = (left, bottom, right - left, top - bottom)
            outline = add_panel_surface(fig, shape, 28.5)
            panels.append(outline)
            titles.append(fig.text(
                (x0 + 18) / width, bounds.y1 - 22 / height, label,
                ha="left", va="baseline", fontsize=14,
                fontweight="bold", color=TEXT_PRIMARY,
            ))
        return panels, titles

    def update_plot(self, *_, request_draw=True):
        self._cancel_scheduled_plot_update()
        for _ in self._update_plot_steps(request_draw=request_draw):
            pass

    def _update_plot_steps(self, *, request_draw=True, cooperative=False):
        current_date = date.today()
        self._calendar_date = current_date
        e = self.e_slider.value() / 10000
        tilt = self.tilt_slider.value() / 100
        phase = self.phase_slider.value()
        reference_e = self.reference_e_slider.value() / 10000
        reference_tilt = self.reference_tilt_slider.value() / 100
        reference_phase = self.reference_phase_slider.value()
        fig = self.canvas.figure
        layout_key = (self._single_column_layout, *fig.bbox.size, fig.dpi)
        parameters = (e, tilt, phase, reference_e, reference_tilt,
                      reference_phase, current_date)
        rebuild = layout_key != self._plot_layout_key
        if not rebuild and parameters == self._plotted_parameters:
            return
        # A partially completed preview must not be mistaken for a finished one.
        self._plotted_parameters = None
        partial = (request_draw and not rebuild and self._plot_backgrounds
                   and self._globe_backgrounds and not self._canvas_resizing)
        self._hide_tooltip()
        self._orbit_hover = None
        result = simulate(e, tilt, phase, samples=360)
        if rebuild:
            self._globe_backgrounds.clear()
            self._plot_backgrounds.clear()
            fig.clear()
            fig.set_layout_engine("none")
            globe_cell, orbit_cell, comparison_cell, annual_cell = (
                self._create_plot_grid(fig, self._single_column_layout)
            )
            fig.set_facecolor(SIDEBAR_BG)
            self.panel_separators, self.panel_titles = self._add_dashboard_panels(
                fig, (globe_cell, orbit_cell, comparison_cell, annual_cell),
                full_width=self._single_column_layout,
            )

            # Give the projected orbit the entire panel below the title.
            orbit_grid = orbit_cell.subgridspec(
                2, 1, height_ratios=(0.13, 0.87),
                hspace=0,
            )
            ax = self._orbit_axis = fig.add_subplot(orbit_grid[1, 0])
            self._plot_regions = {
                "orbit": orbit_cell, "annual": annual_cell, "table": comparison_cell,
            }
            self._orbit_lines = {}
            self._orbit_markers = {}
            self._orbit_labels = []
            self._orbit_bodies = []
        else:
            ax = self._orbit_axis

        def plot_orbit(key, x, y, **kwargs):
            if key not in self._orbit_lines:
                self._orbit_lines[key], = ax.plot(*project_orbit(x, y), **kwargs)
            else:
                self._orbit_lines[key].set_data(*project_orbit(x, y))

        def scatter_orbit(key, x, y, **kwargs):
            if key not in self._orbit_markers:
                self._orbit_markers[key] = ax.scatter(*project_orbit(x, y), **kwargs)
            else:
                marker = self._orbit_markers[key]
                marker.set_offsets(np.column_stack(project_orbit(x, y)))
                marker.set_sizes([kwargs["s"]])
                marker.set_edgecolors(kwargs["edgecolors"])

        anomaly = np.linspace(0, 2 * np.pi, 600)
        ox, oy = orbit_xy(e, anomaly)
        earth_angle = true_anomaly_on_date(e, phase, current_date)
        earth_x, earth_y = orbit_xy(e, np.array([earth_angle]))
        earth_center = (earth_x[0], earth_y[0], 0.0)
        reference_earth_angle = true_anomaly_on_date(
            reference_e, reference_phase, current_date,
        )
        reference_earth_x, reference_earth_y = orbit_xy(
            reference_e, np.array([reference_earth_angle]),
        )
        reference_earth_center = (
            reference_earth_x[0], reference_earth_y[0], 0.0,
        )
        # Opaque globe sprites cover the paths at their true positions.
        plot_orbit("comparison", ox, oy, color=COMPARISON_COLOR, linewidth=2)
        ref_x, ref_y = orbit_xy(reference_e, anomaly)
        reference_dash_pattern = (0, (3.7, 3.7))
        plot_orbit("reference", ref_x, ref_y, color=REFERENCE_COLOR,
                   linewidth=1.8, linestyle=reference_dash_pattern)

        pixels_to_points = 72 / fig.dpi
        if rebuild:
            add_orbit_body(ax, (0, 0), self._orbit_sun_image, 108, 8)
        colors = ["#4c78a8", "#59a14f", "#e15759", "#b07aa1"]
        season_offsets = np.array([0, 90, 180, 270])
        season_angles = np.deg2rad(phase + season_offsets)
        season_names = ["Solstice", "Equinox", "Solstice", "Equinox"]
        season_marker_shapes = ["^", "*", "^", "*"]
        season_points = []
        for angle, color, name, marker_shape in zip(
            season_angles, colors, season_names, season_marker_shapes,
        ):
            sx, sy = orbit_xy(e, np.array([angle]))
            season_points.append(
                (sx[0], sy[0], angle, color, name, marker_shape)
            )

        # Calculate the Comparison perihelion and aphelion positions.
        perihelion_x, perihelion_y = orbit_xy(e, np.array([0.0]))
        aphelion_x, aphelion_y = orbit_xy(e, np.array([np.pi]))
        earth_size = (12 * pixels_to_points) ** 2

        def event_marker_size(marker_shape, circle_size):
            marker_style = MarkerStyle(marker_shape)
            marker_path = marker_style.get_path().transformed(
                marker_style.get_transform(),
            )
            bounds = marker_path.get_extents()
            max_extent = max(bounds.width, bounds.height)
            return circle_size / max_extent ** 2

        # Add Reference event markers first so Comparison markers render above
        # their matching markers when they share a projected position.
        reference_season_angles = np.deg2rad(
            reference_phase + season_offsets
        )
        reference_season_x, reference_season_y = orbit_xy(
            reference_e, reference_season_angles,
        )
        for index, (comparison_event, marker_x, marker_y, marker_shape) in enumerate(zip(
            season_points, reference_season_x, reference_season_y,
            season_marker_shapes,
        )):
            comparison_x, comparison_y = comparison_event[:2]
            markers_coincide = np.array_equal(
                np.array([marker_x, marker_y, 0.018]),
                np.array([comparison_x, comparison_y, 0.018]),
            )
            reference_edge = REFERENCE_COLOR if markers_coincide else "white"
            reference_circle_size = (
                (14 * pixels_to_points) ** 2 if markers_coincide else earth_size
            )
            reference_marker_size = (
                event_marker_size(
                    marker_shape, reference_circle_size,
                )
            )
            scatter_orbit(
                ("reference", index), [marker_x], [marker_y], marker=marker_shape,
                s=reference_marker_size, facecolors=REFERENCE_COLOR,
                edgecolors=reference_edge, linewidths=0.8,
                zorder=20,
            )

        reference_perihelion_x, reference_perihelion_y = orbit_xy(
            reference_e, np.array([0.0]),
        )
        reference_aphelion_x, reference_aphelion_y = orbit_xy(
            reference_e, np.array([np.pi]),
        )
        for marker_x, marker_y, shape in (
            (reference_perihelion_x, reference_perihelion_y, "s"),
            (reference_aphelion_x, reference_aphelion_y, "D"),
        ):
            comparison_x, comparison_y = (
                (perihelion_x, perihelion_y)
                if shape == "s"
                else (aphelion_x, aphelion_y)
            )
            markers_coincide = np.array_equal(
                np.array([marker_x[0], marker_y[0], 0.024]),
                np.array([comparison_x[0], comparison_y[0], 0.024]),
            )
            reference_edge = REFERENCE_COLOR if markers_coincide else "white"
            reference_circle_size = (
                (14 * pixels_to_points) ** 2 if markers_coincide else earth_size
            )
            reference_marker_size = (
                event_marker_size(
                    shape, reference_circle_size,
                )
            )
            scatter_orbit(
                ("reference", shape), marker_x, marker_y, marker=shape,
                s=reference_marker_size, facecolors=REFERENCE_COLOR,
                edgecolors=reference_edge, linewidths=0.8,
                zorder=20,
            )

        # Comparison markers are added after Reference markers, matching the
        # Earth-marker draw order. Their calibrated sizes are reapplied on each
        # plot redraw.
        scatter_orbit(
            ("comparison", "s"), perihelion_x, perihelion_y, marker="s",
            s=event_marker_size("s", earth_size),
            facecolors=COMPARISON_COLOR, edgecolors="white", linewidths=0.7,
            zorder=21,
        )
        scatter_orbit(
            ("comparison", "D"), aphelion_x, aphelion_y, marker="D",
            s=event_marker_size("D", earth_size),
            facecolors=COMPARISON_COLOR, edgecolors="white", linewidths=0.7,
            zorder=21,
        )
        for index, season in enumerate(season_points):
            sx, sy, angle, color, name, marker_shape = season
            scatter_orbit(
                ("comparison", index), [sx], [sy],
                s=event_marker_size(marker_shape, earth_size),
                marker=marker_shape,
                facecolors=COMPARISON_COLOR, edgecolors="white",
                linewidths=0.7, zorder=21,
            )

        # Keep equal scales in projected coordinates: the apparent ellipse
        # comes only from the orthographic view, not arbitrary stretching.
        if rebuild:
            ax.set_aspect("equal", adjustable="box")
            if self._single_column_layout:
                # Use the stacked panel width a bit more aggressively without
                # crowding the outer labels or the legend.
                ax.set_xlim(-1.24, 1.24)
                ax.set_ylim(-0.33, 0.33)
                # Anchor the aspect-constrained plot above the panel center;
                # the legend remains fixed in figure coordinates.
                ax.set_anchor((0.5, 0.8))
            else:
                ax.set_xlim(-1.35, 1.35)
                ax.set_ylim(-0.35, 0.35)
        orbit_events = [
            (project_orbit(*season[:2]), month)
            for season, month in zip(season_points, ("Dec", "Mar", "Jun", "Sep"))
        ] + [
            (project_orbit(perihelion_x[0], perihelion_y[0]), "Perihelion"),
            (project_orbit(aphelion_x[0], aphelion_y[0]), "Aphelion"),
        ]

        # Direction indicator follows the same projection as the orbit.
        arrow_center_angle = np.deg2rad(301.1)
        arrow_angles = np.linspace(arrow_center_angle - 0.15,
                                   arrow_center_angle + 0.15, 20)
        arrow_x, arrow_y = project_orbit(0.8673 * np.cos(arrow_angles),
                                         0.8673 * np.sin(arrow_angles))
        if rebuild:
            ax.plot(arrow_x, arrow_y, color=TEXT_PRIMARY, linewidth=1.1, zorder=30)
            ax.annotate("", xy=(arrow_x[-1], arrow_y[-1]),
                        xytext=(arrow_x[-5], arrow_y[-5]),
                        arrowprops={"arrowstyle": "->", "color": TEXT_PRIMARY,
                                    "linewidth": 1.1, "shrinkA": 0, "shrinkB": 0,
                                    "mutation_scale": 9 * pixels_to_points},
                        zorder=30)
            ax.set_axis_off()
            legend_handles = [
                Line2D([], [], color=REFERENCE_COLOR, linewidth=1.8,
                       linestyle=reference_dash_pattern),
                Line2D([], [], color=COMPARISON_COLOR, linewidth=2, linestyle="-"),
            ]
            panel_bounds = orbit_cell.get_position(fig)
            orbit_legend = ax.legend(
                handles=legend_handles, labels=["Reference (A)", "Comparison (B)"],
                loc="lower right",
                bbox_to_anchor=(panel_bounds.x1 - 12 / fig.bbox.width,
                                panel_bounds.y0 + 8 / fig.bbox.height),
                bbox_transform=fig.transFigure, borderaxespad=0,
                labelcolor=[REFERENCE_COLOR, COMPARISON_COLOR],
                fontsize=11, frameon=False, handlelength=2.2,
                labelspacing=0.35,
            )
            orbit_legend.set_zorder(40)
        else:
            orbit_legend = ax.get_legend()
        # Both full orbital paths, the arrow and all body/event markers are
        # obstacles. Expand marker centers to their visible pixel footprint.
        ax.apply_aspect()
        earth_positions = np.array([project_orbit(*reference_earth_center[:2]),
                                    project_orbit(*earth_center[:2])])
        earth_pixels = ax.transData.transform(earth_positions)
        # Both illustrations represent the same Earth and use the same size.
        # If their centers are visually indistinguishable, display both colors
        # at the shared position rather than enlarging either Earth.
        body_diameter = 34
        for artist in self._orbit_bodies:
            artist.remove()
        self._orbit_bodies = []
        if np.linalg.norm(earth_pixels[0] - earth_pixels[1]) < 1:
            combined = self._orbit_earth_images[0].copy()
            middle = combined.shape[1] // 2
            combined[:, middle:] = self._orbit_earth_images[1][:, middle:]
            self._orbit_bodies.append(
                add_orbit_body(ax, earth_positions[0], combined, body_diameter, 25)
            )
        else:
            for xy, image, zorder in zip(
                earth_positions, self._orbit_earth_images, (24, 25),
            ):
                self._orbit_bodies.append(add_orbit_body(ax, xy, image, body_diameter, zorder))

        marker_x = np.concatenate((reference_season_x, reference_perihelion_x,
                                   reference_aphelion_x, perihelion_x, aphelion_x,
                                   [s[0] for s in season_points]))
        marker_y = np.concatenate((reference_season_y, reference_perihelion_y,
                                   reference_aphelion_y, perihelion_y, aphelion_y,
                                   [s[1] for s in season_points]))
        marker_pixels = ax.transData.transform(np.column_stack(project_orbit(marker_x, marker_y)))
        marker_offsets = np.array([(x, y) for x in (-9, 0, 9) for y in (-9, 0, 9)])
        marker_obstacles = ax.transData.inverted().transform(
            (marker_pixels[:, None, :] + marker_offsets).reshape(-1, 2))
        # Reserve the actual screen-space footprints of the larger body sprites.
        body_obstacles = []
        for center in earth_pixels:
            radius = body_diameter / 2
            offsets = np.linspace(-radius, radius, 9)
            body_obstacles.extend(center + np.array([(x, y) for x in offsets for y in offsets]))
        sun_center = ax.transData.transform((0, 0))
        offsets = np.linspace(-40, 40, 9)
        body_obstacles.extend(sun_center + np.array([(x, y) for x in offsets for y in offsets]))
        obstacles = np.concatenate((np.column_stack(project_orbit(ox, oy)),
                                    np.column_stack(project_orbit(ref_x, ref_y)),
                                    np.column_stack((arrow_x, arrow_y)), marker_obstacles,
                                    ax.transData.inverted().transform(body_obstacles)))
        for artist in self._orbit_labels:
            artist.remove()
        before = len(ax.texts)
        event_labels = place_orbit_labels(ax, orbit_events, obstacles, orbit_legend)
        self._orbit_labels = list(ax.texts[before:])
        reference_events = [
            (project_orbit(x, y), name)
            for x, y, name in zip(reference_season_x, reference_season_y,
                                  ("Dec", "Mar", "Jun", "Sep"))
        ] + [
            (project_orbit(reference_perihelion_x[0], reference_perihelion_y[0]), "Perihelion"),
            (project_orbit(reference_aphelion_x[0], reference_aphelion_y[0]), "Aphelion"),
        ]
        self._orbit_hover = (
            ax,
            [(xy, name, series)
             for events, series in ((reference_events, "Reference (A)"),
                                    (orbit_events, "Comparison (B)"))
             for xy, name in events],
            list(zip(event_labels, orbit_events)),
        )
        if not rebuild:
            # Refresh references before yielding; a full redraw may occur meanwhile.
            self._prepare_orbit_artists()
        if partial:
            if cooperative:
                yield
            self._blit_plot("orbit")
            if cooperative:
                yield
        # Reserve a separate header and a right-hand scale column. The
        # globe axes can now use nearly the full panel height.
        if rebuild:
            globe_panel = globe_cell.get_position(fig)
            panel_width_px = globe_panel.width * fig.bbox.width
            panel_height_px = globe_panel.height * fig.bbox.height
            scale_width_px = 132
            globe_grid = globe_cell.subgridspec(
                3, 3,
                height_ratios=(60, panel_height_px - 72, 12),
                width_ratios=((panel_width_px - scale_width_px) / 2,
                              (panel_width_px - scale_width_px) / 2,
                              scale_width_px),
                wspace=0, hspace=0,
            )
        globe_latitudes = np.linspace(-90, 90, 73)
        globe_longitudes = np.linspace(-180, 180, 145)
        globe_cmap = colormaps["RdBu_r"]
        globe_norm = TwoSlopeNorm(vmin=-250, vcenter=0, vmax=250)
        globe_axes = []
        solstice_distances = {}
        seasons = [("June Solstice", 180), ("December Solstice", 0)]
        for index, (season, offset_deg) in enumerate(seasons):
            # At the selected solstices, declination is exactly ± the tilt.
            solstice_nu = np.deg2rad((phase + offset_deg) % 360)
            radius_au = (1 - e**2) / (1 + e * np.cos(solstice_nu))
            declination, spin_axis, _, _ = season_orientation(
                tilt, phase, solstice_nu
            )
            reference_solstice_nu = np.deg2rad(
                (reference_phase + offset_deg) % 360
            )
            reference_declination, _, _, _ = season_orientation(
                reference_tilt, reference_phase,
                reference_solstice_nu,
            )
            reference_radius_au = (
                1 - reference_e**2
            ) / (
                1 + reference_e * np.cos(reference_solstice_nu)
            )
            solstice_distances[season] = (radius_au, reference_radius_au)
            globe_ax = (fig.add_subplot(globe_grid[1, index]) if rebuild
                        else self.globe_axes[index])
            draw_insolation_globe(
                globe_ax, globe_latitudes, globe_longitudes,
                season, np.rad2deg(declination), tilt, radius_au,
                np.rad2deg(reference_declination), reference_radius_au,
                spin_axis, self.earth_texture,
                globe_cmap, globe_norm, self._rotation_phase,
            )
            if rebuild and self._single_column_layout:
                # Expand both view ranges by 20% about their existing centers.
                # This reduces the globe diameter without moving its title.
                globe_ax.set(xlim=(-1.296, 1.296), ylim=(-1.336, 1.736))
            elif rebuild:
                # Move both globes toward the center of their shared area.
                # Preserve the axes size, title alignment and colorbar slot.
                position = globe_ax.get_position(original=True)
                shift = position.width * 0.15 * (1 if index == 0 else -1)
                globe_ax.set_position(position.translated(shift, 0))
            globe_axes.append(globe_ax)
            if partial:
                if globe_ax in self._globe_backgrounds:
                    self._draw_globes([globe_ax])
                    self.canvas.blit(globe_ax.bbox)
                if cooperative:
                    yield

        self.globe_axes = globe_axes

        angular_difference = (phase - reference_phase + 180) % 360 - 180
        comparison_rows = [
            ("Eccentricity (e)", f"{reference_e:.4f}",
             f"{e:.4f}", f"{e - reference_e:+.4f}"),
            ("Obliquity (ε)", f"{reference_tilt:.2f}°",
             f"{tilt:.2f}°", f"{tilt - reference_tilt:+.2f}°"),
            (
                "Precession (γ)",
                f"{reference_phase:.1f}°", f"{phase:.1f}°",
                f"{angular_difference:+.1f}°",
            ),
            (
                "Sun distance at June solstice",
                f"{solstice_distances['June Solstice'][1]:.3f} AU",
                f"{solstice_distances['June Solstice'][0]:.3f} AU",
                f"{solstice_distances['June Solstice'][0] - solstice_distances['June Solstice'][1]:+.3f} AU",
            ),
            (
                "Sun distance at December solstice",
                f"{solstice_distances['December Solstice'][1]:.3f} AU",
                f"{solstice_distances['December Solstice'][0]:.3f} AU",
                f"{solstice_distances['December Solstice'][0] - solstice_distances['December Solstice'][1]:+.3f} AU",
            ),
        ]
        if rebuild:
            comparison_ax = fig.add_subplot(comparison_cell)
            comparison_ax.set_axis_off()
            self.comparison_table = comparison_ax.table(
                cellText=[list(row) for row in comparison_rows],
                colLabels=(
                    ["Quantity", "Reference (A)", "Comparison (B)", "Difference (B − A)"]
                ),
                colWidths=[0.39, 0.18, 0.20, 0.23],
                cellLoc="center",
                bbox=[0.01, 0.07, 0.98, 0.81],
            )
            self.comparison_table.auto_set_font_size(False)
            self.comparison_table.set_fontsize(10)
            data_row_height = max(
                cell.get_height()
                for (row, _column), cell in self.comparison_table.get_celld().items()
                if row > 0
            )
            for (row, column), cell in self.comparison_table.get_celld().items():
                if row > 0:
                    cell.set_height(data_row_height)
                cell.set_linewidth(0.25)
                cell.set_edgecolor(PANEL_BORDER)
                cell.set_facecolor(PANEL_BG)
                cell.set_text_props(color=TEXT_PRIMARY)
                if row == 0:
                    cell.set_text_props(weight="bold")
                    cell.set_facecolor(PANEL_HEADER_BG)
                    if column == 1:
                        cell.set_text_props(color=REFERENCE_COLOR)
                    elif column == 2:
                        cell.set_text_props(color=COMPARISON_COLOR)
                elif row % 2 == 0:
                    cell.set_facecolor(PANEL_ALT_BG)
                if column == 0:
                    cell.set_text_props(ha="left")

        else:
            for row, values in enumerate(comparison_rows, start=1):
                for column, value in enumerate(values):
                    self.comparison_table[row, column].get_text().set_text(value)

        if partial:
            self._blit_plot("table")
            if cooperative:
                yield
        if rebuild:
            colorbar_map = ScalarMappable(norm=globe_norm, cmap=globe_cmap)
            colorbar_map.set_array([])
            scale_cell = globe_grid[1, 2].get_position(fig)
            # Fixed-pixel insets leave space for the five tick labels and the
            # quantity/unit caption without reducing the globe axes' height.
            scale_x = scale_cell.x0 + 26 / fig.bbox.width
            globe_cell_width_px = globe_grid[1, 0].get_position(fig).width * fig.bbox.width
            scale_height_px = min(scale_cell.height * fig.bbox.height - 34,
                                  globe_cell_width_px * 0.88)
            scale_height = scale_height_px / fig.bbox.height
            # Shift the color scale slightly downward so the ΔTOA caption has
            # a more comfortable gap below the panel header.
            scale_y = scale_cell.y0 + (scale_cell.height - scale_height) / 2 - 8 / fig.bbox.height
            globe_colorbar_ax = fig.add_axes((
                scale_x, scale_y, 16 / fig.bbox.width, scale_height,
            ))
            globe_colorbar = fig.colorbar(
                colorbar_map, cax=globe_colorbar_ax, orientation="vertical",
                ticks=[-250, -125, 0, 125, 250],
            )
            globe_colorbar.ax.tick_params(labelsize=11, length=3, pad=5)
            globe_colorbar.ax.set_title("ΔTOA\n[W/m²]", fontsize=10, pad=10)
            annual = self._annual_axis = fig.add_subplot(annual_cell)
            annual_panel = annual_cell.get_position(fig)
            panel_x, panel_y, panel_width, panel_height = annual_panel.bounds
            # Keep tick labels and axis titles inside the fixed Q4 boundaries.
            bottom_inset = 12 / (panel_height * fig.bbox.height)
            annual_bottom = 0.15 + bottom_inset
            top_inset = 10 / (panel_height * fig.bbox.height)
            annual_height = 0.73 - bottom_inset - top_inset
            if self._single_column_layout:
                # Reserve only the space needed for the axis label and end ticks.
                annual_left = 96 / fig.bbox.width
                annual_right = 32 / fig.bbox.width
            else:
                # Match the compact layout's tighter use of horizontal space
                # while keeping all axis labels safely inside the panel frame.
                annual_left = 84 / fig.bbox.width
                annual_right = 22 / fig.bbox.width
            annual.set_position((
                panel_x + annual_left,
                panel_y + panel_height * annual_bottom,
                panel_width - annual_left - annual_right,
                panel_height * annual_height,
            ))
        annual = self._annual_axis
        reference = simulate(reference_e, reference_tilt,
                             reference_phase, samples=360,
                             latitudes=result["latitude_deg"])
        if rebuild:
            comparison_line, = annual.plot(result["latitude_deg"], result["annual_mean"], color=COMPARISON_COLOR, lw=2,
                        label="Comparison (B)")
            reference_line, = annual.plot(reference["latitude_deg"], reference["annual_mean"], color=REFERENCE_COLOR,
                        lw=1.5, ls=(0, (6, 6)), label="Reference (A)")
            self._annual_lines = comparison_line, reference_line
            annual.set(
                xlabel="Latitude", ylabel="Insolation [W/m²]",
            )
            annual.xaxis.label.set_fontsize(13.5)
            annual.yaxis.label.set_fontsize(13.5)
            for globe_ax in globe_axes:
                globe_title = globe_ax.title
                globe_title.set_fontproperties(
                    annual.yaxis.label.get_fontproperties()
                )
                globe_title.set_color(annual.yaxis.label.get_color())
            annual.tick_params(axis="both", labelsize=12)
            annual.set_xlim(-90, 90)
            annual.set_xticks(np.arange(-90, 91, 30),
                              [f"{v}°".replace("-", "−") for v in range(-90, 91, 30)])
            annual.set_ylim(150, 450)
            annual.set_yticks(np.arange(150, 451, 50))
        else:
            comparison_line, reference_line = self._annual_lines
            comparison_line.set_data(result["latitude_deg"], result["annual_mean"])
            reference_line.set_data(reference["latitude_deg"], reference["annual_mean"])
        comparison_x = np.asarray(result["latitude_deg"])
        comparison_y = np.asarray(result["annual_mean"])
        x_min, x_max = annual.get_xlim()
        y_min, y_max = annual.get_ylim()
        axes_height_points = (
            annual.get_position().height * fig.get_figheight() * 72
        )
        comparison_halfwidth_axes = 1.0 / axes_height_points
        comparison_x_axes = (comparison_x - x_min) / (x_max - x_min)
        comparison_y_axes = (comparison_y - y_min) / (y_max - y_min)
        overlap_vertices = np.concatenate((
            np.column_stack((
                comparison_x_axes,
                comparison_y_axes + comparison_halfwidth_axes,
            )),
            np.column_stack((
                comparison_x_axes[::-1],
                (comparison_y_axes - comparison_halfwidth_axes)[::-1],
            )),
        ))
        overlap_clip = Polygon(
            overlap_vertices, closed=True, transform=annual.transAxes,
        )
        if rebuild:
            overlap_line, = annual.plot(
                reference["latitude_deg"], reference["annual_mean"],
                color=REFERENCE_COLOR, lw=2, ls=(0, (4.5, 4.5)),
                label="_nolegend_", zorder=4,
            )
            self._annual_overlap_line = overlap_line
        else:
            overlap_line = self._annual_overlap_line
            overlap_line.set_data(reference["latitude_deg"], reference["annual_mean"])
        overlap_line.set_clip_path(overlap_clip)
        if rebuild:
            annual.grid(
                color=SLIDER_TRACK, alpha=0.25,
                linestyle="-", linewidth=0.8,
            )
            annual.legend(
                handles=[reference_line, comparison_line],
                loc="upper right", labelcolor=[REFERENCE_COLOR, COMPARISON_COLOR],
                fontsize=11, handlelength=2.2, frameon=False,
            )
            self.summary.configure(text=(
                "This simplified model calculates top-of-atmosphere (TOA) insolation only. "
                "It does not simulate atmospheric effects, clouds, continents, or "
                "ice-sheet feedbacks."
            ))
        self._plot_layout_key = layout_key
        self._plotted_parameters = parameters
        # Keep static panel surfaces, axes, ticks and color scale in the
        # renderer. Only the changing artists are painted on slider updates.
        if rebuild:
            self._prepare_plot_artists()
        if request_draw:
            if partial and self._plot_backgrounds and self._globe_backgrounds:
                self._blit_plot("annual")
            else:
                self.canvas.draw_idle()

    def _prepare_orbit_artists(self):
        orbit = self._orbit_axis
        # Preserve the original insertion order for artists with equal zorder.
        artists = [*orbit.lines, *orbit.collections, *orbit.artists,
                   *orbit.texts, orbit.get_legend()]
        artists = [artist for artist in orbit.get_children() if artist in artists]
        self._plot_artists["orbit"] = (orbit, artists)
        for artist in artists:
            artist.set_animated(True)

    def _prepare_plot_artists(self):
        annual = self._annual_axis
        self._plot_artists = {
            "annual": (annual, [*self._annual_lines, self._annual_overlap_line,
                                annual.get_legend()]),
            "table": (self.comparison_table.axes, [
                cell.get_text()
                for (row, column), cell in self.comparison_table.get_celld().items()
                if row > 0 and column > 0
            ]),
        }
        self.comparison_table.set_animated(True)
        for _, artists in self._plot_artists.values():
            for artist in artists:
                artist.set_animated(True)
        self._prepare_orbit_artists()

    def _draw_plot_artists(self, key):
        axis, artists = self._plot_artists[key]
        for artist in sorted(artists, key=lambda a: a.get_zorder()):
            axis.draw_artist(artist)

    def _cache_plot_backgrounds(self, _event):
        self._plot_backgrounds.clear()
        if not self._plot_regions:
            return
        fig = self.canvas.figure
        for key, cell in self._plot_regions.items():
            # Include labels/legend outside the aspect-constrained orbit axes.
            bounds = fig.transFigure.transform_bbox(cell.get_position(fig))
            if key == "table":
                # Table geometry, headings and labels never change between
                # layout rebuilds. Cache them without the changing values.
                axis, values = self._plot_artists[key]
                for text in values:
                    text.set_visible(False)
                try:
                    axis.draw_artist(self.comparison_table)
                finally:
                    for text in values:
                        text.set_visible(True)
            self._plot_backgrounds[key] = (bounds, self.canvas.copy_from_bbox(bounds))
            self._draw_plot_artists(key)
        # FigureCanvasTkAgg.draw transfers this completed buffer to Tk.

    def _blit_plot(self, key):
        if key in self._plot_backgrounds:
            bounds, background = self._plot_backgrounds[key]
            self.canvas.restore_region(background)
            self._draw_plot_artists(key)
            self.canvas.blit(bounds)


def main():
    root = tk.Tk(className=APP_SHORT_NAME)
    MainWindow(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

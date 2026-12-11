from types import SimpleNamespace

import pytest

from milas.app import position_tooltip


@pytest.mark.parametrize('left,top', [(100, 50), (1920, 0), (-1920, -1080)])
def test_popup_stays_inside_application_on_offset_monitor(left, top):
    root = SimpleNamespace(winfo_rootx=lambda: left, winfo_rooty=lambda: top,
                           winfo_width=lambda: 800, winfo_height=lambda: 600)
    positions = []
    popup = SimpleNamespace(winfo_reqwidth=lambda: 200, winfo_reqheight=lambda: 80,
                            geometry=positions.append)
    position_tooltip(popup, root, left + 40, top + 50, above=top + 20)
    position_tooltip(popup, root, left + 780, top + 590, above=top + 570)
    assert positions == [f'+{left+40}+{top+50}', f'+{left+600}+{top+490}']

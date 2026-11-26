from fontTools.ttLib import TTFont

from core.config import res_dir
from gui import icons


def _constants():
    return {k: v for k, v in vars(icons).items() if k.isupper() and isinstance(v, str)}


def test_icons_in_private_use_area():
    consts = _constants()
    assert len(consts) >= 14
    for name, c in consts.items():
        assert len(c) == 1 and 0xE000 <= ord(c) <= 0xF8FF, name


def test_icons_exist_in_bundled_font():
    cmap = TTFont(res_dir() / 'lucide.ttf').getBestCmap()
    missing = [n for n, c in _constants().items() if ord(c) not in cmap]
    assert missing == []

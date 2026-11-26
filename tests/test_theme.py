from core.config import res_dir
from core.config.theme import ThemeConfig


def test_theme_defaults():
    d = ThemeConfig.DEFAULTS
    assert d['colors']['active'] == [255, 138, 61, 255]
    for key in ('main_file', 'bold_file', 'icon_file'):
        assert (res_dir() / d['fonts'][key]).exists(), key

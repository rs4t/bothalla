from core.config import res_dir
from core.config.theme import ThemeConfig


def test_theme_defaults():
    d = ThemeConfig.DEFAULTS
    assert d['colors']['active'] == [255, 138, 61, 255]
    for key in ('main_file', 'bold_file', 'icon_file'):
        assert (res_dir() / d['fonts'][key]).exists(), key


def test_old_theme_cfg_with_removed_fonts_falls_back(tmp_path, monkeypatch):
    from core.config import settings, theme, network
    for mod in (settings, theme, network):
        monkeypatch.setattr(mod, 'data_dir', lambda: tmp_path)
    (tmp_path / 'theme.cfg').write_text('[fonts]\nmain_file = cq-pixel-min.ttf\nicon_file = Piconic.ttf\n')
    from core.config import Config
    c = Config()
    for path in (c.main_font, c.bold_font, c.icon_font):
        assert path.exists(), path

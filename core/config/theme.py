from pathlib import Path
from .base import Base, data_dir

class ThemeConfig(Base):
    DEFAULTS = {
        'colors': {

            # background
            'bg_primary': [15, 15, 18, 255],
            'bg_secondary': [26, 26, 31, 255],
            'bg_tertiary': [20, 20, 24, 255],
            'bg_quaternary': [34, 34, 40, 255],

            # text
            'text_primary': [230, 230, 234, 255],
            'text_primary_disabled': [138, 138, 148, 255],
            'text_secondary': [255, 255, 255, 255],
            'text_secondary_disabled': [160, 160, 170, 255],

            # widget hover
            'hover': [38, 38, 45, 255],
            'hover_extra': [46, 46, 54, 255],

            # widget active like button click
            'active': [255, 138, 61, 255],
            'active_hover': [255, 155, 87, 255],

            # hyperlinks
            'hyper_text': [255, 138, 61, 255],
            'hyper_hover': [255, 138, 61, 25],

            # stats
            'stats_game': [7, 190, 171, 255],
            'stats_gold': [213, 189, 4, 255],
            'stats_exp': [17, 175, 208, 255],

            # misc
            'transparent': [0, 0, 0, 0],
        },
        'fonts': {
            'main_file': 'Inter-Medium.ttf',
            'main_size': 15,
            'bold_file': 'Inter-SemiBold.ttf',
            'big_size': 22,
            'icon_file': 'Piconic.ttf',
            'icon_size': 16,
        },
    }

    def __init__(self, filepath=None):
        path = Path(filepath) if filepath else data_dir() / 'theme.cfg'
        super().__init__(path, self.DEFAULTS)

    def get_col(self, section, key) -> list[int]:
        val = self.get(section, key)
        return self.to_rgba(val)

    @staticmethod
    def _normalize(color) -> list[int]:
        """parses color formats and returns a [r, g, b, a]"""

        # hex
        if isinstance(color, str):
            color = color.lstrip('#')
            lv = len(color)
            if lv == 6:
                return [int(color[i:i+2], 16) for i in (0, 2, 4)] + [255]
            elif lv == 8:
                return [int(color[i:i+2], 16) for i in (0, 2, 4, 6)]
            return [0, 0, 0, 255]

        # rgb / rgba
        if isinstance(color, (list, tuple)):
            if len(color) == 3:
                return [int(c) for c in color] + [255]
            elif len(color) == 4:
                return [int(c) for c in color]

        # fallback
        return [0, 0, 0, 255]

    @staticmethod
    def to_rgba(color) -> list[int]:
        return ThemeConfig._normalize(color)

    @staticmethod
    def to_hex(color) -> str:
        r, g, b, a = ThemeConfig._normalize(color)

        if a == 255:
            return f'#{r:02x}{g:02x}{b:02x}'
        return f'#{r:02x}{g:02x}{b:02x}{a:02x}'

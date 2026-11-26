# lucide icon glyphs (lucide-static 1.81.0, ISC license, see res/LICENSE-lucide.txt)
# res/lucide.ttf is a subset holding only these glyphs. to add one: look up its codepoint in
# lucide-static/font/lucide.css, add it here, then re-run the subset command in the comment below.
# py -m fontTools.subset lucide.ttf --unicodes=<all codepoints below> --drop-tables+=GSUB,GPOS,GDEF --layout-features= --output-file=res/lucide.ttf

SETTINGS = ''
RETRY = ''      # rotate-ccw
EYE = ''
EYE_OFF = ''
POWER = ''
POWER_OFF = ''
PLAY = ''
SQUARE = ''     # stop
BACK = ''       # arrow-left
HELP = ''       # circle-question-mark
RESET = ''      # undo-2
VOLUME = ''     # volume-2
LINK = ''       # external-link
HEART = ''
GAMES = ''      # gamepad-2
GOLD = ''       # coins
XP = ''         # sparkles
CLOCK = ''      # timer

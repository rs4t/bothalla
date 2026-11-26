# maps the free-text status core sends to a small set of states for the status dot

STATE_COLORS = {
    'idle': [138, 138, 148, 255],
    'running': [61, 220, 132, 255],
    'reconnecting': [255, 138, 61, 255],
    'cooldown': [17, 175, 208, 255],
    'stopping': [138, 138, 148, 255],
    'error': [255, 90, 95, 255],
}

_ERROR = ('failed', 'not found')
_RUNNING_RULES = (  # first match wins
    (('stopping', 'max games'), 'stopping'),
    (('disconnect', 'reconnect', 'try '), 'reconnecting'),
    (('rate limit', 'paused'), 'cooldown'),
)


def classify_status(text, running):
    text = text.lower()
    if any(w in text for w in _ERROR):
        return 'error'
    if not running:
        return 'idle'
    for words, state in _RUNNING_RULES:
        if any(w in text for w in words):
            return state
    return 'running'

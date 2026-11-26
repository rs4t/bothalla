'use strict';
// browser preview only: open index.html?mock. fakes pywebview.api with in-memory state.
if (new URLSearchParams(location.search).has('mock')) {
  const ranges = { match_time: [1, 25], early_dc_thresh: [0, 99], retry_amount: [0, 10], retry_delay: [1, 15], queue_delay: [0, 300],
    game_start_spam: [5, 30], game_load_delay: [5, 30], game_restart_delay: [0, 25], disconnect_delay: [100, 1000], reconnect_delay: [0, 25],
    reconnect_amount: [1, 5], keypress_hold: [0, 200], keypress_delay: [50, 300], beep_frequency: [100, 2000], beep_duration: [10, 1000],
    exp_multiplier: [1, 3], rate_limit_wait_time: [30, 60], max_games_amount: [1, 99] };
  const settings = { match_time: 25, game_start_spam: 12, game_load_delay: 15, disconnect_delay: 100, reconnect_delay: 4, reconnect_amount: 2,
    game_restart_delay: 4, open_menu_hold: false, network_mode: true, retry_amount: 5, retry_delay: 1, early_dc_thresh: 90, online_mode: false,
    queue_delay: 300, keypress_hold: 70, keypress_delay: 150, direct_input: false, key_menu: 'esc', key_up: 'up', key_down: 'down',
    key_left: 'left', key_right: 'right', key_throw: 'v', key_light: 'c', key_heavy: 'x', timer_sound: false, beep_frequency: 500,
    beep_duration: 72, always_on_top: true, auto_launch: false, exp_multiplier: 1, rate_limit_detect: true, rate_limit_wait: true,
    rate_limit_wait_time: 45, max_games: false, max_games_amount: 16, auto_update: false };
  let running = false;
  const push = (e, d) => setTimeout(() => window.bh?.on(e, d), 0);
  window.mockApi = {
    state: async () => ({ settings: { ...settings }, ranges, status: 'inactive', state: 'idle', running, totals: { games: 0, gold: 0, exp: 0 }, version: '0.4.0' }),
    set_setting: async (k, v) => (settings[k] = typeof settings[k] === 'boolean' ? !!v : typeof settings[k] === 'number' ? Math.round(v) : v),
    run: async () => { running = !running; push('status', running ? { text: 'active (12:30)', state: 'running' } : { text: 'inactive', state: 'idle' }); return running; },
    oops: async () => push('status', { text: 'not running', state: 'idle' }),
    toggle_window: async () => null,
    game_running: async () => false, launch_game: async () => true, close_game: async () => {},
    estimate: async m => ({ gold: m * 8, exp: m * 52, multiplier: settings.exp_multiplier }),
    capture_hotkey: async k => new Promise(r => setTimeout(() => r({ [k]: 'k' }), 800)),
    set_menu_key: async v => (settings.key_menu = v),
    beep: async () => {}, reset_beep: async () => ({ beep_frequency: 500, beep_duration: 72 }),
    reset_timings: async () => ({ game_start_spam: 12 }), lobby_setup: async () => true, stop_setup: async () => {},
    check_update: async () => ({ message: 'up to date! (0.4.0)', available: false }),
    open_url: async () => {}, resize: async () => {}, minimize: async () => {}, close: async () => {},
  };
}

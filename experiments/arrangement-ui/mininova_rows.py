"""MiniNova Perform Rows from the front-panel control matrix."""

PROFILE = 'Novation MiniNova'
KNOBS = ('Tweak 1', 'Tweak 2', 'Tweak 3', 'Tweak 4')
ROWS = {
    'Tweak 1–4': KNOBS,
    'FX / Tweak 5–8': ('Tweak 5', 'Tweak 6', 'Tweak 7', 'FX Level (8)'),
    'Filter': ('Resonance', 'Tracking', 'Type', 'Drive'),
    'Filter envelope': ('Attack', 'Decay', 'Sustain', 'Release'),
    'Amp envelope': ('Attack', 'Decay', 'Sustain', 'Release'),
    'Oscillator': ('Osc 1 V Sync', 'Osc 1 Density', 'Osc 2 V Sync', 'Osc 2 Density'),
}
FIRST_ROW = next(iter(ROWS))

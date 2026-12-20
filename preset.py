import math
import rgl_acoustic as acoustic

PROFILES = {
    "Direct": (0.0, 0.0, 0.0),
    "Balanced": (1.5, -0.5, 0.5),
    "Bass Boost": (4.0, -0.5, 0.0),
    "Music": (2.5, 0.8, 1.5),
    "Night": (-4.0, -1.5, -2.0),
    **acoustic.PROFILES,
}

BANDS = ("bass", "mid", "treble")

def settings(profile="Direct", gains=None, effects=None):
    if not isinstance(profile, str) or profile not in PROFILES:
        raise ValueError("Nieznany profil Equalizera.")
    if gains is None:
        gains = dict(zip(BANDS, PROFILES[profile]))
    if not isinstance(gains, dict) or set(gains) != set(BANDS):
        raise ValueError("Ustaw trzy pasma Equalizera.")
    if any(type(value) not in (int, float) or not math.isfinite(value) or not -6 <= value <= 4
           for value in gains.values()):
        raise ValueError("Dozwolony zakres pasma to −6…+4 dB.")
    state = {"profile": profile, "gains": dict(zip(BANDS, PROFILES["Direct"])) if profile == "Direct" else gains}
    if profile in acoustic.PROFILES:
        state["effects"] = acoustic.defaults(profile) if effects is None else acoustic.control(effects)
    elif effects is not None:
        raise ValueError("Efekty wymagają profilu Acoustic lub Acoustic Night.")
    return state

def preset(state, volume=35):
    if state["profile"] == "Direct":
        return {"output": {"blocklist": [], "plugins_order": []}}
    gains = state["gains"]
    headroom = 1 + sum(max(0, gain) for gain in gains.values())
    if state["profile"] == "Night":
        headroom += 4
    channel = {
        f"band{i}": {"type": kind, "mode": "APO (DR)", "slope": "x1", "solo": False, "mute": False,
                     "gain": gains[name], "frequency": hz, "q": q, "width": 4.0}
        for i, (name, kind, hz, q) in enumerate((
            ("bass", "Lo-shelf", 105.0, .7), ("mid", "Bell", 2500.0, 1.0),
            ("treble", "Hi-shelf", 8000.0, .7),
        ))
    }
    parsed = {"output": {
        "blocklist": [], "plugins_order": ["equalizer#0", "limiter#0"],
        "equalizer#0": {
            "bypass": False, "input-gain": -headroom, "output-gain": 0.0, "mode": "IIR",
            "num-bands": 3, "split-channels": False, "balance": 0.0,
            "pitch-left": 0.0, "pitch-right": 0.0, "left": channel, "right": channel,
        },
        "limiter#0": {
            "bypass": False, "input-gain": 0.0, "output-gain": 0.0, "threshold": -1.0,
            "gain-boost": False, "lookahead": 5.0, "attack": 2.0, "release": 12.0,
            "mode": "Herm Thin", "oversampling": "None", "dithering": "None",
            "sidechain-type": "Internal", "stereo-link": 100.0,
        },
    }}
    if state["profile"] in acoustic.PROFILES:
        acoustic.augment(parsed["output"], state, volume)
    return parsed

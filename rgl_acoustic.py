"""Preset settings for native EasyEffects 8.1.2 effects used by RGL Acoustic."""

import math


PROFILES = {
    "Acoustic": (0.5, 0.0, 0.5),
    "Acoustic Night": (-2.0, 0.0, -0.5),
}
DEFAULTS = {
    "Acoustic": (55, 40, 35, 40, 0, 20),
    "Acoustic Night": (25, 20, 15, 20, 65, 20),
}
EFFECTS = {
    "bass": "bass_enhancer",
    "crystal": "crystalizer",
    "stereo": "stereo_tools",
    "loudness": "loudness",
    "compressor": "compressor",
    "presence": "equalizer",
}
URIS = {
    "bass": "http://calf.sourceforge.net/plugins/BassEnhancer",
    "stereo": "http://calf.sourceforge.net/plugins/StereoTools",
    "loudness": "http://lsp-plug.in/plugins/lv2/loud_comp_stereo",
    "compressor": "http://lsp-plug.in/plugins/lv2/sc_compressor_stereo",
}


def defaults(profile):
    return {name: {"enabled": level > 0, "amount": level or 40}
            for name, level in zip(EFFECTS, DEFAULTS[profile])}


def control(items):
    if not isinstance(items, dict) or set(items) != set(EFFECTS):
        raise ValueError("Wymagany jest pełny zestaw ustawień Acoustic Engine.")
    for item in items.values():
        if (not isinstance(item, dict) or set(item) != {"enabled", "amount"}
                or type(item["enabled"]) is not bool or type(item["amount"]) is not int
                or not 1 <= item["amount"] <= 100):
            raise ValueError("Intensywność efektu to liczba całkowita od 1 do 100.")
    return items


def calibrated_volume(volume):
    if type(volume) not in (int, float) or not math.isfinite(volume) or not 0 <= volume <= 100:
        raise ValueError("Poziom odtwarzacza musi mieścić się w zakresie 0–100.")
    # Use 5 percentage point steps. The loudness model compensates only playback
    # attenuation and does not infer a physical SPL or change master volume.
    return int(round(volume / 5)) * 5


def augment(output, state, volume):
    mixes = state["effects"]
    levels = {name: effect["amount"] / 100 for name, effect in mixes.items() if effect["enabled"]}
    eq = output["equalizer#0"]
    # Leave room for non-linear enhancement and the two stereo channels.
    eq["input-gain"] -= 5.0 + (3.0 if state["profile"] == "Acoustic Night" else 0.0)
    if "presence" in levels:
        eq["num-bands"] = 4
        template = eq["left"]["band1"]
        for side in ("left", "right"):
            eq[side]["band3"] = {**template, "frequency": 2850.0, "gain": levels["presence"] * 2.5,
                                 "q": .85}
    body = {}

    def add(key, options):
        if key in levels:
            body[EFFECTS[key] + "#0"] = {"bypass": False, "input-gain": 0.0, "output-gain": 0.0, **options}

    mix = levels.get
    add("bass", {"amount": -15 + 10 * mix("bass", 0), "harmonics": 5.0, "scope": 115.0,
                 "floor": 35.0, "floor-active": True, "blend": -2.0})
    add("crystal", {"adaptive-intensity": False, "fixed-quantum": False, "transition-band": 120.0,
                    "oversampling": False, "oversampling-quality": 5.0,
                    **{f"band{i}": {"intensity": weight * mix("crystal", 0), "mute": False, "bypass": False}
                       for i, weight in enumerate((0, 0, 0, 0, .4, .6, .9, 1.2, 1.7, 2.0, 2.0, 1.4, .7))}})
    add("stereo", {"mode": "LR > LR (Stereo Default)", "side-level": 2.5 * mix("stereo", 0),
                   "middle-level": 0.0, "stereo-base": 0.0, "delay": 0.0, "stereo-phase": 0.0,
                   "dry": -100.0, "wet": 0.0})
    lift = mix("loudness", 0) * min(14.0, -20.0 * math.log10(max(.15, calibrated_volume(volume) / 100)))
    add("loudness", {"mode": "IIR", "fft": "4096", "std": "ISO226-2023", "iir-approximation": "Normal",
                     "volume": -lift, "output-gain": lift, "clipping": False, "clipping-range": 6.0})
    amount = mix("compressor", 0)
    add("compressor", {"mode": "Downward", "attack": 13.0, "release": 115.0, "threshold": -16.0 - 8 * amount,
                       "ratio": 1.0 + 2.5 * amount, "knee": -4.0, "makeup": 0.0,
                       "dry": -80.01, "wet": 0.0,
                       "sidechain": {"type": "Feed-forward", "mode": "RMS", "source": "Middle"}})
    output.update(body)
    output["plugins_order"] = ["equalizer#0", *body, "limiter#0"]
    return output


def expected_chain(state):
    effects = state.get("effects", {})
    return ("equalizer", *(EFFECTS[key] for key in EFFECTS if key != "presence" and effects.get(key, {}).get("enabled")),
            "limiter")

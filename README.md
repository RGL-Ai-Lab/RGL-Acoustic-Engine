# RGL Acoustic Engine
Standalone offline preset generator extracted from RGL's EasyEffects 8.1.2 integration. No service changes, network access or automatic audio routing.

Run `python3 generate.py Acoustic --volume 35 > Acoustic.json` and import the output preset into EasyEffects. Requires compatible Calf/LSP plugins and EasyEffects. Start at low playback volume. Acoustic Night is also available. Volume is a model input, not a physical SPL measurement.

Experimental extract: generator tested across seven profiles and three volume levels; importing this standalone version and physical listening remain unverified. Original isolated DSP tests measured 21.67 ms latency, not a universal guarantee.

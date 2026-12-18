# Models

# Frontend
 - I created a web page with React to visualize the tabs and to have the ability to play them back aswell.
 - For a better listening experience I first downloaded a custom distorted guitar soundfont.
 (https://www.musical-artifacts.com/artifacts/1777)
 - After that for more distortion I intercepted alphaTab's audio output and rerouted it through a custom Web Audio API signal chain (pre-gain -> high-pass filter -> distortion -> cabinet IR -> master volume)

 **How the interception works**

 Because AlphaTab creates its own internal AudioContext and doesn't expose a simple "insert effect here" hook, we monkey-patched AudioNode.prototype.connect inside useEffect:

- Save the original method: const origConnect = AudioNode.prototype.connect;

- Intercept speaker connections: Whenever any AudioNode calls .connect(destination) where destination instanceof AudioDestinationNode (the speakers), we catch it instead of letting it go straight out.

- Build the chain once per context: We store a single promise (ctx._metalChainPromise) on the AudioContext so the distortion chain and cabinet Impulse Response (cab.wav) are only created and decoded once, even if multiple nodes connect.

- Reroute the audio: Once the chain is ready, we call origConnect.call(this, chain.input, ...args) to send AlphaTab's synth output into the start of our effects chain instead of the speakers.

**The distortion signal chain**

Inside createMetalChain(), the audio passes through five Web Audio nodes in the same order as a real metal guitar rig:

- Pre-Gain (GainNode): Boosts the clean/raw SoundFont signal before it hits the distortion stage. Pushing a hotter signal in produces tighter, more saturated clipping.

- Tight Filter (BiquadFilterNode, highpass at ~120–150 Hz): Cuts muddy sub-bass frequencies before distortion—similar to putting a Tube Screamer in front of a high-gain amp so palm mutes stay tight instead of flubby.

- Distortion (WaveShaperNode): Applies a nonlinear mathematical transfer curve (makeDistortionCurve) to clip the waveform and generate harmonics. Setting oversample = '4x' reduces digital aliasing (harsh, metallic artifacts).

- Cabinet Impulse Response (ConvolverNode): Convolves the distorted signal with a real guitar cabinet recording (cab.wav). Without a cab IR, raw digital distortion sounds thin and fizzy; the IR applies the natural EQ and resonance of a guitar speaker.

- Master Volume (GainNode): Controls final output level and compensates for volume loss from the cab IR before sending the signal to audioCtx.destination.

 ## Issues
 ### Playback
 - During playback in AlphaTab, both the audio and the visual cursor were completely skipping over certain bars (for example, jumping straight from Bar 9 to Bar 11). Testing on the official AlphaTab website confirmed the bug was in the .tex file syntax, not in React, the SoundFont, or the Web Audio distortion chain.

**Why it happened**

- In AlphaTex, an explicit per-note duration (like r.4 or 0.6.16) permanently changes the active duration for all following notes until another duration is declared. The dataset, however, was written under the assumption that section tokens (:8, :16) stay active as the default and .4 / .16 only apply to a single note.

**How I fixed it**

- I wrote a Python preprocessing script (fix_tex.py) to normalize the .tex files by tracking the active section duration (:1, :2, :4, :8, :16, :32, :64) and automatically restoring it after any single-note .duration override.

Two AlphaTex parser edge cases had to be handled in the script:

- Ignoring string numbers and chord internals: A naive regex matched .4 in (5.4 (fret 5, string 4) and injected :8 inside chord parentheses. We fixed this by only matching real duration tokens (r.4, fret.string.dur, or ).dur) and tracking an in_chord flag.

- Never placing :duration before a barline (|): Injecting :8 immediately after a bar-ending note like r.16 | produced r.16 :8 |, which throws an Unexpected 'Pipe' parse error. We fixed this with a need_restore flag that waits and inserts :8 right before the next plain note or rest instead.
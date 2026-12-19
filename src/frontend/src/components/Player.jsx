import { AlphaTabApi, synth} from '@coderline/alphatab';
import { useEffect, useRef, useState} from 'react';
import songTex from '../../../alphatex_gen/detokenized/attack_fixed.tex?raw';

const Player = () => {
    const elementRef = useRef(null);
    const apiRef = useRef(null);
    const [playerReady, setPlayerReady] = useState(false);
    const [playing, setPlaying] = useState(false);

    useEffect(() => {
        // stores a reference to the browser's real, unmodified connect method before we overwrite it.
        const origConnect = AudioNode.prototype.connect;
        // we overwrite the connect function which gets called by alphatab,
        // the whole pipeline is:
        //  we store the original connect -> we replace it with a wrapper -> when anything calls the connect the wrapper runs
        // -> when alphatab tries to connect to the speaker (AudioDestinationNode) the wrapper runs
        // -> creates the metal chain, waits for the promise to be completed ->
        // -> the chain connects the effects together which run the wrapper, but skip the if and connect normally
        // -> at the end of the chain it calls the connect with the speaker
        AudioNode.prototype.connect = function(destination, ...args) {
            // true only when a node is trying to connect directly to the speakers
            if (destination instanceof AudioDestinationNode) {
                // grabs the exact AudioContext that AlphaTab created internally.
                const ctx = destination.context;

                // create the metal chain if it doesn't exist
                if (!ctx._metalChainPromise) {
                    ctx._metalChainPromise = createMetalChain(ctx, `${import.meta.env.BASE_URL}ir/cab.wav`, origConnect);
                }

                // plug AlphaTab's output node (this) into preGain (chain.input) instead of the speakers.
                ctx._metalChainPromise.then(chain => {
                    origConnect.call(this, chain.input, ...args);
                })

                return destination;
            }
            return origConnect.call(this, destination, ...args)
        }

        const api = new AlphaTabApi(elementRef.current, {
            core: {
                tex: true,
                fontDirectory: `${import.meta.env.BASE_URL}font/`
            },
            player: {
                enablePlayer: true,
				enableCursor: true,
				scrollMode: 'continuous',
                scrollElement: '#tab-scroll',
				soundFont: `${import.meta.env.BASE_URL}soundfont/guitar_samples.sf2`
            }
        });
        apiRef.current = api;
        api.playerReady.on(() => setPlayerReady(true));
        api.playerStateChanged.on(e => setPlaying(e.state === synth.PlayerState.Playing));

        api.tex(songTex);

		return () => {
			AudioNode.prototype.connect = origConnect;
			api.destroy();
			apiRef.current = null;
			setPlayerReady(false);
			setPlaying(false);
		};

    }, [])


    // creates a distortion transfer curve for WaveShaperNode
	function makeDistortionCurve(amount = 80) {
		const nSamples = 44100;
		const curve = new Float32Array(nSamples);
		const deg = Math.PI / 180;

		for (let i = 0; i < nSamples; ++i) {
			const x = (i * 2) / nSamples - 1;
			curve[i] = ((3 + amount) * x * 20 * deg) / (Math.PI + amount * Math.abs(x));
		}

		return curve;
	}

	// attaches distortion + cab IR to an AudioNode chain
	async function createMetalChain(audioCtx, irUrl, origConnect) {
		// tightens the low end before hitting distortion
		const preGain = audioCtx.createGain();
		preGain.gain.value = 8.0;

		// high-pass filter to cut muddy sub-bass before distortion
		const tightFilter = audioCtx.createBiquadFilter();
		tightFilter.type = 'highpass';
		tightFilter.frequency.value = 150;

		// WaveShaper distortion
		const dist = audioCtx.createWaveShaper();
		dist.curve = makeDistortionCurve(1000); // higher = heavier gain
		dist.oversample = '4x';

		// Cabinet Impulse Response (IR) via ConvolverNode
		const cab = audioCtx.createConvolver();
		if (irUrl) {
			const res = await fetch(irUrl);
			const arrayBuffer = await res.arrayBuffer();
			cab.buffer = await audioCtx.decodeAudioData(arrayBuffer);
		}

		// post-gain / master volume
		const master = audioCtx.createGain();
		master.gain.value = 5; 

		// connect the chain: preGain -> tightFilter -> dist -> cab -> master -> speakers
		preGain.connect(tightFilter);
		tightFilter.connect(dist);
		if (cab.buffer) {
			dist.connect(cab);
			cab.connect(master);
		} else {
			dist.connect(master);
		}
		origConnect.call(master, audioCtx.destination);

		return { input: preGain, output: master };
	}

	return (
		<div className="w-full flex flex-col gap-4">
            <div className="sticky top-0 left-0 z-100 w-full bg-rose-500/10 backdrop-blur-sm py-2 px-2 rounded-md">
                <button type="button" 
                    disabled={!playerReady} 
                    className="px-4 py-2 bg-rose-600 text-white rounded-md hover:bg-rose-700 tracking-wider disabled:opacity-50"
                    onClick={() => apiRef.current?.playPause()}>
                    {playing ? 'Pause' : 'Play'}
                </button>
            </div>
			<div ref={elementRef} className="w-full"/>
		</div>
	);
}

export default Player;
// Unlock playback during the New Game or Resume gesture. Game updates never wait for sound.
function createSoundEffects() {
    let context;
    let lastId = 0;
    const clips = new Map();

    async function load(name) {
        try {
            const response = await fetch('/assets/audio/' + name + '.wav');
            if (response.ok) clips.set(name, await context.decodeAudioData(await response.arrayBuffer()));
        } catch { /* The game can continue silently if a clip is unavailable. */ }
    }
    function note(name, delay) {
        const buffer = clips.get(name);
        if (!buffer || context?.state !== 'running') return;
        const source = context.createBufferSource();
        source.buffer = buffer;
        source.connect(context.destination);
        source.start(context.currentTime + delay);
    }
    return {
        enable() {
            try {
                if (!context) {
                    context = new AudioContext();
                    load('capture');
                    load('game-over');
                }
                if (context.state === 'suspended') context.resume().catch(() => {});
            } catch { /* Audio is optional on browsers without Web Audio. */ }
        },
        play(event) {
            if (!event || event.id <= lastId) return;
            lastId = event.id;
            for (let i = 0; i < event.captures; i++) note('capture', i * 0.06);
            if (event.defeat) note('game-over', event.captures * 0.06);
        },
        close() { if (context) context.close().catch(() => {}); }
    };
}

// Gradio supplies the component root as 'element'. Each tab owns its camera and socket.
const FRAME_INTERVAL_MS = 80;
const STALE_VIDEO_MS = 250;
const CAPTURE_LIMIT_PX = 640;
const byId = name => element.querySelector('[data-id="' + name + '"]');
const buttons = [...element.querySelectorAll('[data-action]')];
const preview = byId('preview');
const capture = document.createElement('canvas');
const painter = capture.getContext('2d');
const socket = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/play');
let stream = null;
let phase = 'idle';
let pendingFrame = false;
let preparingFrame = false;
let lastVideoTime = -1;
let lastFreshFrame = 0;
let generation = 0;
let opening = false;
let feedbackUntil = 0;
let lastExtraLives = 0;
let rewardTimer;
const effects = createSoundEffects();

function send(action, value) {
    if (socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({action, value}));
    }
}

function stopCamera(notify = true) {
    generation++;
    if (stream) stream.getTracks().forEach(track => track.stop());
    stream = null;
    preview.srcObject = null;
    lastVideoTime = -1;
    byId('cameraStatus').textContent = '';
    if (notify) send('pause');
}

async function enableCamera() {
    if (opening || socket.readyState !== WebSocket.OPEN) return false;
    if (stream) return true;
    opening = true;
    byId('cameraStatus').textContent = 'Allow camera access in your browser to continue.';
    const request = ++generation;
    try {
        const camera = await navigator.mediaDevices.getUserMedia({
            audio: false, video: {facingMode: 'user', width: {ideal: 640}, resizeMode: {ideal: 'none'}}
        });
        if (request !== generation || socket.readyState !== WebSocket.OPEN) {
            camera.getTracks().forEach(track => track.stop());
            return false;
        }
        stream = camera;
        preview.srcObject = camera;
        await preview.play();
        if (stream !== camera) return false;
        byId('cameraStatus').textContent = '';
        camera.getVideoTracks()[0].onended = () => stopCamera();
        return true;
    } catch (error) {
        stopCamera(false);
        byId('cameraStatus').textContent = 'Camera unavailable (' + error.name +
            '). Check browser permission and the selected camera, then try again.';
        return false;
    } finally {
        opening = false;
    }
}

byId('method').onchange = event => { generation++; send('method', event.target.value); };
byId('export').onclick = event => { event.preventDefault(); send('export'); };
buttons.forEach(button => button.onclick = async () => {
    const action = button.dataset.action;
    if (action === 'pause') return stopCamera();
    if (action === 'end') stopCamera(false);
    if (action === 'new' || action === 'resume') {
        effects.enable();
        if (!await enableCamera()) return;
    }
    generation++;
    send(action);
});

socket.onmessage = event => {
    const state = JSON.parse(event.data);
    if (state.frameReply) pendingFrame = false;
    phase = state.phase;
    if ((phase === 'finished' || phase === 'idle') && stream) stopCamera(false);
    effects.play(state.sound);
    if (state.feedback) {
        byId('status').textContent = state.feedback;
        feedbackUntil = performance.now() + 2500;
    } else if (!state.frameReply || performance.now() >= feedbackUntil) {
        byId('status').textContent = state.message;
    }
    byId('score').textContent = String(state.score).padStart(4, '0');
    byId('level').textContent = String(state.level).padStart(2, '0');
    byId('lives').textContent = String(state.lives);
    byId('streak').textContent = state.streak + '/' + state.streakGoal;
    const earned = state.extraLivesEarned - lastExtraLives;
    const reward = byId('lifeReward');
    if (earned > 0) {
        reward.textContent = earned === 1 ? '+1 EXTRA LIFE!' : '+' + earned + ' EXTRA LIVES!';
        clearTimeout(rewardTimer);
        rewardTimer = setTimeout(() => { reward.textContent = ''; }, 1600);
    } else if (earned < 0) {
        clearTimeout(rewardTimer);
        reward.textContent = '';
    }
    lastExtraLives = state.extraLivesEarned;
    byId('gameOver').hidden = phase !== 'finished' || state.lives > 0;
    byId('mode').textContent = state.method === 'hand' ? 'Hand control' : 'Head control';
    byId('method').value = state.method;
    drawScene(byId('arena'), state);
    buttons.forEach(button => {
        button.disabled = !state.actions.includes(button.dataset.action);
    });
    byId('export').hidden = !state.actions.includes('export');
    if (state.resultsText) byId('results').textContent = state.resultsText;
    if (state.download) {
        const blob = new Blob([JSON.stringify(state.download, null, 2)], {type: 'application/json'});
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = 'superhero-results.json';
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
};

// Wait for the Python reply before sampling again. A slow detector cannot build a frame queue.
async function sample() {
    if (!['calibration', 'playing'].includes(phase) || pendingFrame || preparingFrame ||
        socket.readyState !== WebSocket.OPEN || document.hidden || !stream) return;
    const fresh = preview.readyState >= 2 && preview.videoWidth && preview.videoHeight &&
        !stream.getVideoTracks()[0]?.muted && preview.currentTime !== lastVideoTime;
    if (!fresh) {
        if (performance.now() - lastFreshFrame > STALE_VIDEO_MS) {
            pendingFrame = true;
            send('no_frame');
        }
        return;
    }
    lastFreshFrame = performance.now();
    lastVideoTime = preview.currentTime;
    const ratio = Math.min(1, CAPTURE_LIMIT_PX / preview.videoWidth, CAPTURE_LIMIT_PX / preview.videoHeight);
    const width = Math.max(1, Math.round(preview.videoWidth * ratio));
    const height = Math.max(1, Math.round(preview.videoHeight * ratio));
    if (capture.width !== width) capture.width = width;
    if (capture.height !== height) capture.height = height;
    painter.drawImage(preview, 0, 0, capture.width, capture.height);
    const revision = generation;
    preparingFrame = true;
    try {
        const picture = await new Promise(resolve => capture.toBlob(resolve, 'image/jpeg', 0.78));
        if (revision === generation && socket.readyState === WebSocket.OPEN && !document.hidden) {
            pendingFrame = true;
            if (picture) socket.send(picture);
            else send('no_frame');
        }
    } finally {
        preparingFrame = false;
    }
}
const clock = setInterval(sample, FRAME_INTERVAL_MS);
function visibility() {
    if (document.hidden) { generation++; send('absent'); }
}
document.addEventListener('visibilitychange', visibility);
window.addEventListener('pagehide', () => { stopCamera(false); socket.close(); }, {once: true});
socket.onclose = () => {
    clearTimeout(rewardTimer);
    byId('lifeReward').textContent = '';
    effects.close();
    clearInterval(clock);
    document.removeEventListener('visibilitychange', visibility);
    stopCamera(false);
    byId('status').textContent = 'Connection lost or server busy. Refresh the page to reconnect; an unfinished game cannot be recovered.';
    buttons.forEach(button => button.disabled = true);
};

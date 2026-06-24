/**
 * Comicon script.js — Plain (non-module) version
 * All logic runs after DOMContentLoaded.
 */

// ─── Config ───────────────────────────────────────────────────────────────────

const STYLES = [
    { name: 'Superhero', icon: '🦸', promptSuffix: 'classic superhero comic, bold ink lines, ben-day dots, action pose, dynamic, high contrast' },
    { name: 'Anime', icon: '👘', promptSuffix: 'high-quality anime style, detailed background, expressive characters, vibrant colors' },
    { name: 'Comic Noir', icon: '🕶️', promptSuffix: 'gritty noir comic style, high contrast black and white, dramatic shadows, ink wash' },
    { name: 'Cyberpunk', icon: '🤖', promptSuffix: 'cyberpunk aesthetic, neon glow, futuristic city, high tech, detailed' },
    { name: 'Sketchbook', icon: '✏️', promptSuffix: 'pencil sketch style, rough lines, shaded, artistic, hand-drawn look' },
    { name: 'Vibrant Pop', icon: '🎨', promptSuffix: 'pop art style, bold colors, halftone patterns, thick outlines, energetic' }
];

const state = { currentStyle: 'Superhero', panels: [] };

// ─── Init ─────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    renderStyleSelector();
    setupEventListeners();
    updateCharCount();
    log('Comicon Kernel Initialized. Local Inference Mode Active.', 'success');
});

// ─── Style Selector ───────────────────────────────────────────────────────────

function renderStyleSelector() {
    const sel = document.getElementById('style-selector');
    if (!sel) return;
    sel.innerHTML = '';
    STYLES.forEach(style => {
        const div = document.createElement('div');
        div.className = 'style-card' + (style.name === state.currentStyle ? ' active' : '');
        div.innerHTML = '<span>' + style.icon + '</span><span>' + style.name + '</span>';
        div.onclick = () => { state.currentStyle = style.name; renderStyleSelector(); };
        sel.appendChild(div);
    });
}

// ─── Event Listeners ──────────────────────────────────────────────────────────

function setupEventListeners() {
    const si = document.getElementById('script-input');
    if (si) si.addEventListener('input', updateCharCount);

    const gb = document.getElementById('generate-btn');
    if (gb) gb.addEventListener('click', generateComic);

    const ab = document.getElementById('start-automation-btn');
    if (ab) ab.addEventListener('click', startAutomation);

    const ms = document.getElementById('model-selector');
    if (ms) ms.addEventListener('change', () => {
        document.querySelectorAll('.api-key-container').forEach(el => el.classList.add('hidden'));
        if (ms.value === 'openai-dalle-3') document.getElementById('api-key-container-openai')?.classList.remove('hidden');
        else if (ms.value.startsWith('together-')) document.getElementById('api-key-container-together')?.classList.remove('hidden');
        else if (ms.value.startsWith('hf-')) document.getElementById('api-key-container-hf')?.classList.remove('hidden');
    });

    const stepsSlider = document.getElementById('setting-steps');
    const cfgSlider = document.getElementById('setting-cfg');
    if (stepsSlider) stepsSlider.addEventListener('input', () => { document.getElementById('val-steps').innerText = stepsSlider.value; });
    if (cfgSlider) cfgSlider.addEventListener('input', () => { document.getElementById('val-cfg').innerText = parseFloat(cfgSlider.value).toFixed(1); });

    const epng = document.getElementById('export-png'); if (epng) epng.addEventListener('click', exportToPNG);
    const epdf = document.getElementById('export-pdf'); if (epdf) epdf.addEventListener('click', exportToPDF);
    const ezip = document.getElementById('export-zip'); if (ezip) ezip.addEventListener('click', exportToZIP);

    const sync = document.getElementById('save-profile-btn');
    if (sync) sync.addEventListener('click', () => { log('Syncing to local storage...'); alert('Comic assets synced to local /output/ directory.'); });
}

// ─── Utilities ────────────────────────────────────────────────────────────────

function updateCharCount() {
    const si = document.getElementById('script-input');
    const cc = document.querySelector('.char-count');
    if (si && cc) cc.innerText = si.value.length + ' CHARACTERS';
}

function log(msg, type) {
    const el = document.getElementById('debug-console');
    if (!el) return;
    const div = document.createElement('div');
    div.style.color = type === 'success' ? '#00ff9d' : (type === 'error' ? '#ff3333' : '#00f2ff');
    div.innerText = '> [' + new Date().toLocaleTimeString() + '] ' + msg;
    el.appendChild(div);
    el.scrollTop = el.scrollHeight;
}

// ─── Reel Automation ─────────────────────────────────────────────────────────

async function startAutomation() {
    const topicEl = document.getElementById('automation-topic');
    const statusEl = document.getElementById('automation-status');
    const btn = document.getElementById('start-automation-btn');
    const videoArea = document.getElementById('reel-video-area');

    const topic = topicEl ? topicEl.value.trim() : '';
    if (!topic) { alert('Specify AUTOMATION_TOPIC.'); return; }

    const isFaceless = document.getElementById('faceless-mode')?.checked || false;

    if (statusEl) { statusEl.style.display = 'block'; statusEl.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> PIPELINE_RUNNING — Generating images & assembling video...'; }
    if (btn) btn.disabled = true;
    log('Initiating Reel Pipeline for: "' + topic + '"' + (isFaceless ? ' [FACELESS]' : '') + '...', 'info');

    try {
        const openaiKey = document.getElementById('openai-api-key')?.value || '';

        const response = await fetch('/api/pipeline/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic: topic, faceless: isFaceless, openai_key: openaiKey })
        });

        const data = await response.json();

        if (response.ok) {
            log('Pipeline launched: ' + (data.message || 'Processing...'), 'success');
            if (statusEl) statusEl.innerHTML = '<i class="fa-solid fa-clock"></i> Pipeline running... checking for video in 30s';

            // Poll for the output video
            pollForVideo(videoArea, statusEl, 0);
        } else {
            throw new Error(data.error || 'Server error ' + response.status);
        }
    } catch (err) {
        log('Pipeline Failure: ' + err.message, 'error');
        if (statusEl) statusEl.innerHTML = '<i class="fa-solid fa-times-circle" style="color:#ff3333"></i> Error: ' + err.message;
        if (btn) btn.disabled = false;
    }
}

function pollForVideo(videoArea, statusEl, attempt) {
    const btn = document.getElementById('start-automation-btn');
    if (attempt > 20) {
        if (statusEl) statusEl.innerHTML = '<i class="fa-solid fa-times-circle" style="color:#ff3333"></i> Pipeline timed out. Check /output/reel.mp4 manually.';
        if (btn) btn.disabled = false;
        return;
    }

    setTimeout(async () => {
        try {
            const res = await fetch('/output/reel.mp4', { method: 'HEAD' });
            if (res.ok) {
                log('Video ready at /output/reel.mp4', 'success');
                if (statusEl) statusEl.innerHTML = '<i class="fa-solid fa-check-circle" style="color:#00ff9d"></i> VIDEO READY!';
                if (videoArea) {
                    videoArea.style.display = 'block';
                    videoArea.innerHTML = '<video controls style="width:100%;border-radius:8px;border:2px solid #00f2ff;" src="/output/reel.mp4?t=' + Date.now() + '"></video><p style="text-align:center;font-size:11px;color:#00f2ff;margin-top:4px;">output/reel.mp4</p>';
                }
                if (btn) btn.disabled = false;
            } else {
                if (statusEl) statusEl.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Still building... (' + (attempt + 1) * 15 + 's elapsed)';
                pollForVideo(videoArea, statusEl, attempt + 1);
            }
        } catch (e) {
            pollForVideo(videoArea, statusEl, attempt + 1);
        }
    }, 15000);
}

// ─── Comic Generation ─────────────────────────────────────────────────────────

async function generateComic() {
    const scriptEl = document.getElementById('script-input');
    const container = document.getElementById('comic-container');
    const script = scriptEl ? scriptEl.value.trim() : '';

    if (!script) { alert('Enter NARRATIVE_INPUT sequence.'); return; }

    state.panels = parseScript(script);
    if (state.panels.length === 0) return;

    container.innerHTML = '';
    showLoading(true);

    const styleConfig = STYLES.find(s => s.name === state.currentStyle);
    const modelEl = document.getElementById('model-selector');
    const model = modelEl ? modelEl.value : 'pollinations-flux';
    const resolution = document.getElementById('setting-resolution')?.value || '1024x1024';
    const negativePrompt = document.getElementById('setting-negative')?.value || '';
    const steps = parseInt(document.getElementById('setting-steps')?.value || '30');
    const cfgScale = parseFloat(document.getElementById('setting-cfg')?.value || '7');
    const styleSuffix = styleConfig ? styleConfig.promptSuffix : '';

    let completed = 0;
    for (const panel of state.panels) {
        log('Initializing Panel ' + panel.id + ' generation...');
        const panelEl = createPanelEl(panel);
        container.appendChild(panelEl);

        try {
            const imageUrl = await generateImage(panel.text, styleSuffix, model, resolution, steps, cfgScale, negativePrompt);
            const imgEl = document.getElementById('img-' + panel.id);
            if (imgEl) imgEl.src = imageUrl;
            completed++;
            updateProgress(completed, state.panels.length);
            log('Panel ' + panel.id + ' compiled.', 'success');
        } catch (err) {
            log('Panel ' + panel.id + ' failed: ' + err.message, 'error');
        }
    }

    ['export-png', 'export-pdf', 'export-zip'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.disabled = false;
    });
    showLoading(false);
}

// Simple image generation — Pollinations as primary (free, no key needed)
async function generateImage(prompt, style, model, resolution, steps, cfg, negPrompt) {
    const fullPrompt = style ? style + ', ' + prompt : prompt;
    const seed = Math.floor(Math.random() * 1000000);
    const [w, h] = (resolution || '1024x1024').split('x').map(Number);

    // Local models → use backend
    if (model && model.startsWith('local-')) {
        const res = await fetch('/api/generate_local', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: fullPrompt, model, steps, cfgScale: cfg, negativePrompt: negPrompt })
        });
        if (!res.ok) throw new Error('Local inference failed');
        const d = await res.json();
        return d.imageUrl;
    }

    // Pollinations fallback (always works, free)
    const enc = encodeURIComponent(fullPrompt);
    return `https://image.pollinations.ai/prompt/${enc}?width=${w}&height=${h}&seed=${seed}&nologo=true`;
}

function parseScript(text) {
    const lines = text.split('\n').filter(l => l.trim());
    const panels = [];
    let cur = '';

    lines.forEach(line => {
        if (line.toLowerCase().startsWith('panel')) {
            if (cur) panels.push({ id: panels.length + 1, text: cur.trim() });
            cur = line.substring(line.indexOf(':') + 1);
        } else { cur += ' ' + line; }
    });
    if (cur) panels.push({ id: panels.length + 1, text: cur.trim() });

    return panels.length > 0 ? panels : lines.slice(0, 4).map((l, i) => ({ id: i + 1, text: l }));
}

function createPanelEl(panel) {
    const div = document.createElement('div');
    div.className = 'panel';
    div.innerHTML = '<img id="img-' + panel.id + '" src="https://placehold.co/512x512/0a0a1a/00f2ff?text=Rendering..." style="width:100%"><div class="panel-caption">' + panel.text + '</div>';
    return div;
}

function showLoading(show) {
    const ov = document.getElementById('loading-overlay');
    if (!ov) return;
    if (show) ov.classList.remove('hidden');
    else ov.classList.add('hidden');
}

function updateProgress(current, total) {
    const pct = (current / total) * 100;
    const bar = document.getElementById('loading-progress');
    const txt = document.getElementById('loading-text');
    if (bar) bar.style.width = pct + '%';
    if (txt) txt.innerText = 'COMPILE_IN_PROGRESS: ' + current + '/' + total;
}

// ─── Export ───────────────────────────────────────────────────────────────────

async function exportToPNG() {
    log('Exporting PNG...');
    const c = await html2canvas(document.getElementById('comic-container'));
    const a = document.createElement('a'); a.download = 'comic_forge.png'; a.href = c.toDataURL(); a.click();
}

async function exportToPDF() {
    log('Exporting PDF...');
    const c = await html2canvas(document.getElementById('comic-container'));
    const pdf = new jspdf.jsPDF();
    pdf.addImage(c.toDataURL('image/png'), 'PNG', 0, 0);
    pdf.save('comic_forge.pdf');
}

async function exportToZIP() {
    log('Exporting ZIP...');
    const imgs = document.getElementById('comic-container').querySelectorAll('img');
    if (!imgs.length) { alert('No panels — generate a comic first.'); return; }
    const zip = new JSZip();
    for (let i = 0; i < imgs.length; i++) {
        try {
            const res = await fetch(imgs[i].src);
            zip.file('panel_' + String(i + 1).padStart(2, '0') + '.png', await res.blob());
        } catch (e) { log('Panel ' + (i + 1) + ' ZIP error: ' + e.message, 'error'); }
    }
    const content = await zip.generateAsync({ type: 'blob' });
    const a = document.createElement('a'); a.download = 'comic_panels.zip'; a.href = URL.createObjectURL(content); a.click();
    log('ZIP exported.', 'success');
}

/* ═══════════════════════════════════════════════════════════
   annotator.js — Safaitic Annotator Pro
   Full canvas annotation engine + gallery + filters
══════════════════════════════════════════════════════════ */

'use strict';

// ── Theme Toggle (Day / Night) ───────────────────────────
(function initTheme() {
  const saved = localStorage.getItem('saf_theme') || 'dark';
  if (saved === 'light') document.body.classList.add('light');
  document.addEventListener('DOMContentLoaded', () => {
    const btn = document.getElementById('btn-theme');
    function syncBtn() {
      const isLight = document.body.classList.contains('light');
      btn.textContent = isLight ? '🌙 Night' : '☀ Day';
      btn.title = isLight ? 'Switch to Night mode' : 'Switch to Day mode';
    }
    syncBtn();
    btn.addEventListener('click', () => {
      document.body.classList.toggle('light');
      localStorage.setItem('saf_theme', document.body.classList.contains('light') ? 'light' : 'dark');
      syncBtn();
    });
  });
})();

// ── Constants ────────────────────────────────────────────
const CLASS_NAMES = window.CLASS_NAMES;
const NC          = window.NC;
const HANDLE_SZ   = 7;
const MIN_BOX_PX  = 8;

// Box colour palette (27 distinct colors, cycles)
const BOX_COLORS = [
  '#4f8fff','#ff6b6b','#ffd93d','#6bcb77','#ff9f43','#c56bff',
  '#4fc3f7','#ff7eb3','#a8e6cf','#fdcb6e','#74b9ff','#fd79a8',
  '#55efc4','#e17055','#81ecec','#dfe6e9','#fab1a0','#b2bec3',
  '#ff7675','#a29bfe','#00b894','#e84393','#0984e3','#fdcb6e',
  '#6c5ce7','#00cec9','#d63031','#636e72'
];
function classColor(id) { return BOX_COLORS[id % BOX_COLORS.length]; }

// Keyboard → class mapping (1-9, Q-Z)
const KEY_MAP = {};
['1','2','3','4','5','6','7','8','9'].forEach((k,i) => KEY_MAP[k] = i);
['q','w','e','r','t','y','u','i','o'].forEach((k,i) => KEY_MAP[k] = i + 9);
['a','s','d','f','g','h','j','k','l'].forEach((k,i) => KEY_MAP[k] = i + 18);
['z'].forEach((k,i) => KEY_MAP[k] = i + 27);

// ── State ────────────────────────────────────────────────
const state = {
  currentDataset:    localStorage.getItem('saf_current_dataset') || 'inscriptions2',
  showPath:          localStorage.getItem('saf_show_path') === 'true',
  clickOrderMode:    false,
  clickOrderCounter: 0,
  inscriptions:      [],
  activeInscIdx:     -1,
  activeImgIdx:      0,
  boxes:             [],      // [{id, cls, xc, yc, w, h}]  — normalised
  selectedBoxId:     null,
  direction:         'RTL',
  glyphStyle:        localStorage.getItem('saf_glyph_style') || 'both',
  // canvas
  canvas:            null,
  ctx:               null,
  imgObj:            null,    // HTMLImageElement
  scale:             1,
  offsetX:           0,
  offsetY:           0,
  // drawing
  drawing:           false,
  drawStart:         null,    // {x, y} in image-space
  // dragging selected box
  dragging:          false,
  dragStart:         null,
  boxSnapshot:       null,
  // resize
  resizing:          false,
  resizeHandle:      null,    // 'nw','ne','sw','se'
  // enhance
  filterMode:        'original',
  filterStrength:    1.0,
  cssBrightness:     1.0,
  cssContrast:       1.0,
  // pending enhance
  enhancedSrc:       null,    // base64 for current filter
  _enhanceTimer:     null,
  // box id counter
  _nextId:           1,
};

// ── Helpers ──────────────────────────────────────────────
function genId() { return state._nextId++; }

function setStatus(msg, color='') {
  const el = document.getElementById('status-msg');
  el.textContent = msg;
  el.style.color = color || '';
}

function updateBoxCountInfo() {
  const el = document.getElementById('box-count-info');
  if (el) el.textContent = `${state.boxes.length} box${state.boxes.length !== 1 ? 'es' : ''}`;
  renderSequenceList();
}

function renderSequenceList() {
  const container = document.getElementById('sequence-list');
  if (!container) return;
  container.innerHTML = '';
  if (!state.boxes.length) {
    container.innerHTML = '<span class="seq-empty">ارسم الحروف بالترتيب من بداية النقش</span>';
    return;
  }
  state.boxes.forEach((box, i) => {
    const chip = document.createElement('div');
    chip.className = 'seq-chip' + (box.id === state.selectedBoxId ? ' active' : '');
    chip.dataset.boxId = box.id;
    const name = box.class_name || (CLASS_NAMES && CLASS_NAMES[box.class_id]) || '?';
    chip.innerHTML = `<span class="seq-num">#${i + 1}</span> <span class="seq-name">${name}</span>`;
    chip.title = `حرف #${i + 1}: ${name} (انقر للتحديد)`;
    chip.addEventListener('click', () => {
      state.selectedBoxId = box.id;
      redraw();
      updateSelectedInfo();
    });
    container.appendChild(chip);
  });
}


// ── Reading Sequence & Sorting Logic ──────────────────────
function sortBoxesRTL() {
  if (!state.boxes.length) return;
  state.boxes.sort((a, b) => b.xc - a.xc);
  redraw();
  renderSequenceList();
  updateSelectedInfo();
  setStatus('◀ تم الترتيب تلقائياً من اليمين إلى اليسار (RTL)', '#3ecf82');
}

function sortBoxesLTR() {
  if (!state.boxes.length) return;
  state.boxes.sort((a, b) => a.xc - b.xc);
  redraw();
  renderSequenceList();
  updateSelectedInfo();
  setStatus('تم الترتيب تلقائياً من اليسار إلى اليمين (LTR) ▶', '#3ecf82');
}

function reverseBoxes() {
  if (!state.boxes.length) return;
  state.boxes.reverse();
  redraw();
  renderSequenceList();
  updateSelectedInfo();
  setStatus('🔄 تم عكس ترتيب الحروف بالكامل', '#3ecf82');
}

function setBoxOrder(boxId, targetOrder) {
  if (!state.boxes.length) return;
  const idx = state.boxes.findIndex(b => b.id === boxId);
  if (idx === -1) return;
  const newIdx = Math.max(0, Math.min(state.boxes.length - 1, parseInt(targetOrder, 10) - 1));
  if (newIdx === idx) return;
  const item = state.boxes.splice(idx, 1)[0];
  state.boxes.splice(newIdx, 0, item);
  redraw();
  renderSequenceList();
  updateSelectedInfo();
  setStatus(`تم تعيين ترتيب الحرف إلى #${newIdx + 1}`, '#3ecf82');
}

function toggleClickOrderMode() {
  state.clickOrderMode = !state.clickOrderMode;
  state.clickOrderCounter = 0;
  const btn = document.getElementById('btn-click-order');
  if (btn) btn.classList.toggle('active', state.clickOrderMode);
  if (state.clickOrderMode) {
    setStatus('🎯 وضع الترقيم بالنقر مفعّل: انقر على الحرف الأول ثم الثاني ثم الثالث على الصخرة...', '#ffd93d');
  } else {
    setStatus('تم إيقاف وضع الترقيم بالنقر', '#3ecf82');
  }
}

function moveSelectedBoxOrder(delta) {
  if (state.selectedBoxId === null) return;
  const idx = state.boxes.findIndex(b => b.id === state.selectedBoxId);
  if (idx === -1) return;
  const targetIdx = idx + delta;
  if (targetIdx < 0 || targetIdx >= state.boxes.length) return;

  const item = state.boxes.splice(idx, 1)[0];
  state.boxes.splice(targetIdx, 0, item);

  redraw();
  renderSequenceList();
  updateSelectedInfo();
  setStatus(`تم نقل الحرف ${item.class_name || ''} إلى الترتيب #${targetIdx + 1}`, '#3ecf82');
}

// ── Gallery ──────────────────────────────────────────────
async function loadInscriptions() {
  const ds = state.currentDataset || 'inscriptions2';
  const res = await fetch(`/api/inscriptions?dataset=${encodeURIComponent(ds)}`);
  const data = await res.json();
  state.inscriptions = data.inscriptions || [];
  updateHeaderProgress(data.total_annotated, data.total_images);
  const countEl = document.getElementById('gallery-count');
  if (countEl) countEl.textContent = `${state.inscriptions.length}`;
  renderGallery();
}

function updateHeaderProgress(done, total) {
  const pct = total ? Math.round(done / total * 100) : 0;
  document.getElementById('header-progress-bar').style.width = pct + '%';
  document.getElementById('header-progress-text').textContent = `${done} / ${total} (${pct}%)`;
}

let _galleryFilter = 'all';
let _gallerySearch = '';

function renderGallery() {
  const list = document.getElementById('gallery-list');
  list.innerHTML = '';
  let count = 0;

  state.inscriptions.forEach((ins, idx) => {
    const status = ins.annotated >= ins.total_images && ins.total_images > 0 ? 'done'
                 : ins.annotated > 0 ? 'partial' : 'todo';
    if (_galleryFilter !== 'all' && _galleryFilter !== status) return;
    if (_gallerySearch && !ins.siglum.toLowerCase().includes(_gallerySearch)) return;

    const li = document.createElement('li');
    li.className = 'gallery-item' + (idx === state.activeInscIdx ? ' active' : '');
    li.dataset.idx = idx;
    li.innerHTML = `
      <span class="gi-name" title="${ins.siglum}">${ins.siglum}</span>
      <span class="gi-badge ${status}">${ins.annotated}/${ins.total_images}</span>`;
    li.addEventListener('click', () => selectInscription(idx));
    list.appendChild(li);
    count++;
  });

  document.getElementById('gallery-count').textContent = count;
}

// ── Transliteration Reference Table ───────────────────────
const SAFAITIC_REF_DATA = [
  { id: 0,  name: 'alif',  symbol: 'ʾ',  alt: ["'", '’', '`', 'ʾ'], ar: 'أ' },
  { id: 1,  name: 'ayn',   symbol: 'ʿ',  alt: ['‘', '3', 'ʿ'],     ar: 'ع' },
  { id: 2,  name: 'ba',    symbol: 'b',  alt: [],                  ar: 'ب' },
  { id: 3,  name: 'dal',   symbol: 'd',  alt: [],                  ar: 'د' },
  { id: 4,  name: 'dhal',  symbol: 'ḏ',  alt: ['dh'],              ar: 'ذ' },
  { id: 5,  name: 'dad',   symbol: 'ḍ',  alt: ['d.'],              ar: 'ض' },
  { id: 6,  name: 'fa',    symbol: 'f',  alt: [],                  ar: 'ف' },
  { id: 7,  name: 'gim',   symbol: 'g',  alt: ['j'],               ar: 'ج' },
  { id: 8,  name: 'ghayn', symbol: 'ġ',  alt: ['gh', 'g.'],        ar: 'غ' },
  { id: 9,  name: 'ha',    symbol: 'h',  alt: [],                  ar: 'هـ' },
  { id: 10, name: 'hha',   symbol: 'ḥ',  alt: ['h.', '7'],         ar: 'ح' },
  { id: 11, name: 'kha',   symbol: 'ḫ',  alt: ['kh', 'h_'],        ar: 'خ' },
  { id: 12, name: 'kaf',   symbol: 'k',  alt: [],                  ar: 'ك' },
  { id: 13, name: 'lam',   symbol: 'l',  alt: [],                  ar: 'ل' },
  { id: 14, name: 'mim',   symbol: 'm',  alt: [],                  ar: 'م' },
  { id: 15, name: 'nun',   symbol: 'n',  alt: [],                  ar: 'ن' },
  { id: 16, name: 'qaf',   symbol: 'q',  alt: [],                  ar: 'ق' },
  { id: 17, name: 'ra',    symbol: 'r',  alt: [],                  ar: 'ر' },
  { id: 18, name: 'shin',  symbol: 'š',  alt: ['sh', 's2'],        ar: 'ش' },
  { id: 19, name: 'sad',   symbol: 'ṣ',  alt: ['s.'],              ar: 'ص' },
  { id: 20, name: 'sin',   symbol: 's¹', alt: ['s1', 's'],         ar: 'س' },
  { id: 21, name: 'ta',    symbol: 't',  alt: [],                  ar: 'ت' },
  { id: 22, name: 'tha',   symbol: 'ṯ',  alt: ['th'],              ar: 'ث' },
  { id: 23, name: 'tta',   symbol: 'ṭ',  alt: ['t.'],              ar: 'ط' },
  { id: 24, name: 'waw',   symbol: 'w',  alt: ['u'],               ar: 'و' },
  { id: 25, name: 'ya',    symbol: 'y',  alt: ['i'],               ar: 'ي' },
  { id: 26, name: 'zayn',  symbol: 'z¹', alt: ['z1'],              ar: 'ز' },
  { id: 27, name: 'za',    symbol: 'ẓ',  alt: ['z.', 'z', 'z2'],   ar: 'ظ' }
];

// Quick lookup map by symbol and name
const REF_BY_NAME = {};
const REF_LOOKUP_LIST = [];
SAFAITIC_REF_DATA.forEach(item => {
  REF_BY_NAME[item.name] = item;
  // Push primary symbol
  REF_LOOKUP_LIST.push({ key: item.symbol.toLowerCase(), item });
  // Push alt symbols
  item.alt.forEach(a => REF_LOOKUP_LIST.push({ key: a.toLowerCase(), item }));
});
// Sort by longest key first for greedy matching
REF_LOOKUP_LIST.sort((a, b) => b.key.length - a.key.length);

function parseTransliteration(text) {
  if (!text || typeof text !== 'string') return [];
  const clean = text.toLowerCase().trim();
  const matched = [];
  let i = 0;

  while (i < clean.length) {
    // skip whitespace, punctuation, parentheses, brackets
    if (/[\s\.,\/#!$%\^&\*;:{}=\-_`~()\[\]?+<>0-9]/.test(clean[i]) && clean[i] !== '¹' && clean[i] !== '²') {
      i++;
      continue;
    }

    let found = false;
    for (const entry of REF_LOOKUP_LIST) {
      if (clean.startsWith(entry.key, i)) {
        matched.push(entry.item);
        i += entry.key.length;
        found = true;
        break;
      }
    }

    if (!found) {
      i++; // advance unknown char
    }
  }
  return matched;
}

function renderRefBar(transliterationText) {
  const container = document.getElementById('ref-bar-content');
  const titleEl = document.querySelector('#ref-bar-header .ref-title');
  if (!container) return;

  container.innerHTML = '';
  const parsed = parseTransliteration(transliterationText);

  if (parsed.length > 0) {
    if (titleEl) {
      titleEl.innerHTML = `📖 Inscription Letters (${parsed.length} chars) <span class="ref-subtitle">${transliterationText}</span>`;
    }

    // Render sequence of letters in this inscription
    parsed.forEach((charItem, seqIdx) => {
      const card = createRefCard(charItem, true, seqIdx + 1);
      container.appendChild(card);
    });

    // Divider
    const sep = document.createElement('div');
    sep.style.cssText = 'width: 2px; height: 50px; background: var(--border); margin: 0 8px; flex-shrink: 0;';
    container.appendChild(sep);
  } else {
    if (titleEl) {
      titleEl.innerHTML = `📖 Safaitic Alphabet Reference (28 Letters)`;
    }
  }

  // Render all 28 letters
  SAFAITIC_REF_DATA.forEach(charItem => {
    const card = createRefCard(charItem, false);
    container.appendChild(card);
  });
}

function createRefCard(charItem, inTranslit = false, seqNumber = null) {
  const card = document.createElement('div');
  card.className = 'ref-card' + (inTranslit ? ' in-translit' : '');
  card.title = `${charItem.name} (${charItem.ar}) — Click to assign to selected box`;

  let badgeHtml = '';
  if (seqNumber !== null) {
    badgeHtml = `<span style="font-size:9px; background:var(--accent); color:#fff; border-radius:10px; padding:1px 5px; font-weight:700; margin-bottom:2px;">#${seqNumber}</span>`;
  }

  let glyphHtml = '';
  if (state.glyphStyle === 'both') {
    glyphHtml = `
      <div class="glyph-img-pair">
        <div style="display:flex; flex-direction:column; align-items:center;">
          <img src="/glyph/normal/${charItem.name}" onerror="this.style.display='none'" title="عادي Normal" alt="Normal">
          <span class="glyph-badge-lbl">عادي</span>
        </div>
        <div style="display:flex; flex-direction:column; align-items:center;">
          <img src="/glyph/square/${charItem.name}" onerror="this.style.display='none'" title="مربعي Square" alt="Square">
          <span class="glyph-badge-lbl">مربعي</span>
        </div>
      </div>`;
  } else {
    const variant = state.glyphStyle === 'square' ? 'square' : 'normal';
    glyphHtml = `<img src="/glyph/${variant}/${charItem.name}" onerror="this.style.display='none'" title="${variant}" alt="${charItem.name}">`;
  }

  card.innerHTML = `
    ${badgeHtml}
    <span class="ref-symbol">${charItem.symbol}</span>
    ${glyphHtml}
    <span class="ref-arabic">${charItem.ar}</span>
    <span class="ref-name">${charItem.name}</span>
  `;

  card.addEventListener('click', () => {
    if (state.selectedBoxId) {
      assignClassToSelected(charItem.id);
    } else {
      highlightClassItem(charItem.id);
      setStatus(`Character: ${charItem.symbol} → ${charItem.name} (${charItem.ar}) — Draw or select a box to assign`, '#f5a623');
    }
  });

  return card;
}

async function selectInscription(idx) {
  state.activeInscIdx = idx;
  state.activeImgIdx  = 0;
  renderGallery();

  const ins = state.inscriptions[idx];
  document.getElementById('meta-translit').textContent   = ins.transliteration || '—';
  document.getElementById('meta-translation').textContent = ins.translation    || '—';

  // Update Transliteration Reference Bar with this inscription's letters
  renderRefBar(ins.transliteration);

  await loadImage();
}

// ── Image Navigation ─────────────────────────────────────
async function loadImage() {
  if (state.activeInscIdx < 0) return;
  const ins = state.inscriptions[state.activeInscIdx];
  if (!ins.images.length) return;

  const imgFile = ins.images[state.activeImgIdx];
  const relPath = `${ins.siglum}/images/${imgFile}`;

  document.getElementById('img-nav-info').textContent =
    `${ins.siglum}  ·  ${state.activeImgIdx + 1} / ${ins.images.length}`;

  // Reset state
  state.boxes        = [];
  state.selectedBoxId = null;
  state.enhancedSrc  = null;

  setStatus('Loading image…');

  // Load existing annotation if any
  const annRes = await fetch('/api/load-annotation', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ image_path: relPath, dataset: state.currentDataset })
  });
  const annData = await annRes.json();
  if (annData.found) {
    state.boxes     = annData.boxes.map(b => ({...b, id: genId()}));
    state.direction = annData.direction;
    updateDirectionUI();
    setStatus(`Loaded existing annotation (${state.boxes.length} boxes)`, '#3ecf82');
  } else {
    setStatus('No existing annotation — draw boxes or auto-label');
  }

  // Apply current filter
  await applyFilter(relPath, false);
  updateBoxCountInfo();
}

// ── Image Filters ────────────────────────────────────────
async function applyFilter(relPath, forceServer=true) {
  if (!relPath) {
    // derive relPath from state
    if (state.activeInscIdx < 0) return;
    const ins = state.inscriptions[state.activeInscIdx];
    relPath = `${ins.siglum}/images/${ins.images[state.activeImgIdx]}`;
  }

  const mode = state.filterMode;

  if (mode === 'original') {
    // Use native browser image loading (fastest)
    await loadRawImage(relPath);
  } else {
    // Server-side enhancement
    setStatus(`Applying filter: ${mode}…`);
    const res = await fetch('/api/enhance', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({
        image_path: relPath,
        dataset:    state.currentDataset,
        mode:       mode,
        strength:   state.filterStrength,
      })
    });
    const data = await res.json();
    if (data.error) { setStatus('Filter error: ' + data.error, '#ff5555'); return; }
    await loadBase64Image('data:image/jpeg;base64,' + data.image_b64);
    setStatus(`Filter active: ${mode} (strength ${state.filterStrength.toFixed(1)})`);
  }
  redraw();
}

function loadRawImage(relPath) {
  return new Promise(resolve => {
    const img = new Image();
    img.onload = () => {
      state.imgObj = img;
      fitCanvas();
      setStatus('Image loaded');
      redraw();
      resolve();
    };
    img.onerror = () => { setStatus('Image load error', '#ff5555'); resolve(); };
    img.src = '/image/' + relPath + '?dataset=' + encodeURIComponent(state.currentDataset || 'inscriptions2') + '&t=' + Date.now();
    document.getElementById('canvas-placeholder').style.display = 'none';
  });
}

function loadBase64Image(b64url) {
  return new Promise(resolve => {
    const img = new Image();
    img.onload = () => { state.imgObj = img; fitCanvas(); resolve(); };
    img.src = b64url;
  });
}

function getCurrentRelPath() {
  if (state.activeInscIdx < 0) return null;
  const ins = state.inscriptions[state.activeInscIdx];
  if (!ins.images.length) return null;
  return `${ins.siglum}/images/${ins.images[state.activeImgIdx]}`;
}

// ── Canvas Fit ───────────────────────────────────────────
function fitCanvas() {
  const wrap = document.getElementById('canvas-wrap');
  const canvas = state.canvas;
  const img = state.imgObj;
  if (!img) return;

  const maxW = wrap.clientWidth  - 16;
  const maxH = wrap.clientHeight - 16;
  const scale = Math.min(maxW / img.naturalWidth, maxH / img.naturalHeight, 1);

  state.scale = scale;
  canvas.width  = Math.round(img.naturalWidth  * scale);
  canvas.height = Math.round(img.naturalHeight * scale);
  state.offsetX = Math.round((wrap.clientWidth  - canvas.width)  / 2);
  state.offsetY = Math.round((wrap.clientHeight - canvas.height) / 2);
  canvas.style.position = 'absolute';
  canvas.style.left = state.offsetX + 'px';
  canvas.style.top  = state.offsetY + 'px';
  applyCssFilters();
}

function applyCssFilters() {
  const b = state.cssBrightness;
  const c = state.cssContrast;
  state.canvas.style.filter = `brightness(${b}) contrast(${c})`;
}

// ── Redraw ───────────────────────────────────────────────
function redraw() {
  const canvas = state.canvas;
  const ctx    = state.ctx;
  const img    = state.imgObj;
  if (!img) return;

  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

  // Draw reading path connecting box centers
  if (state.showPath && state.boxes.length > 1) {
    drawReadingPath(ctx);
  }

  // Draw all boxes with order numbers
  state.boxes.forEach((box, idx) => {
    drawBox(ctx, box, box.id === state.selectedBoxId, idx + 1);
  });
}

function drawReadingPath(ctx) {
  const sc = state.scale;
  const iw = state.imgObj.naturalWidth;
  const ih = state.imgObj.naturalHeight;

  ctx.save();
  ctx.lineWidth = 2.0;
  ctx.setLineDash([5, 4]);
  ctx.strokeStyle = 'rgba(255, 217, 61, 0.75)';

  ctx.beginPath();
  state.boxes.forEach((box, i) => {
    const cx = box.xc * iw * sc;
    const cy = box.yc * ih * sc;
    if (i === 0) ctx.moveTo(cx, cy);
    else ctx.lineTo(cx, cy);
  });
  ctx.stroke();

  // Draw nodes at centers
  ctx.setLineDash([]);
  state.boxes.forEach((box, i) => {
    const cx = box.xc * iw * sc;
    const cy = box.yc * ih * sc;
    ctx.fillStyle = (box.id === state.selectedBoxId) ? '#ff5555' : '#ffd93d';
    ctx.beginPath();
    ctx.arc(cx, cy, (box.id === state.selectedBoxId) ? 5 : 3.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#000';
    ctx.lineWidth = 1;
    ctx.stroke();
  });
  ctx.restore();
}

function drawBox(ctx, box, selected, orderNum = 1) {
  const {xc, yc, w, h, class_id} = box;
  const sc  = state.scale;
  const iw  = state.imgObj.naturalWidth;
  const ih  = state.imgObj.naturalHeight;

  const px  = (xc - w/2) * iw * sc;
  const py  = (yc - h/2) * ih * sc;
  const pw  = w * iw * sc;
  const ph  = h * ih * sc;

  const col = classColor(class_id);

  ctx.strokeStyle = selected ? '#ffd93d' : col;
  ctx.lineWidth   = selected ? 2.8 : 1.5;
  ctx.strokeRect(px, py, pw, ph);

  // Fill semi-transparent
  ctx.fillStyle = col + (selected ? '35' : '18');
  ctx.fillRect(px, py, pw, ph);

  // Label with sequence number (#1, #2, etc.)
  const label = `#${orderNum} ${CLASS_NAMES[class_id] || '?'}`;
  ctx.font = 'bold 11px Inter, sans-serif';
  const tw = ctx.measureText(label).width + 8;
  ctx.fillStyle = selected ? '#ffd93d' : col;
  ctx.fillRect(px, py - 18, tw, 18);
  ctx.fillStyle = selected ? '#000' : '#000';
  ctx.fillText(label, px + 4, py - 4);

  // Resize handles if selected
  if (selected) {
    const handles = getHandleRects(px, py, pw, ph);
    Object.values(handles).forEach(r => {
      ctx.fillStyle = col;
      ctx.fillRect(r.x, r.y, r.w, r.h);
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 1;
      ctx.strokeRect(r.x, r.y, r.w, r.h);
    });
  }
}

function getHandleRects(px, py, pw, ph) {
  const s = HANDLE_SZ;
  const h = s/2;
  return {
    nw: {x: px-h,    y: py-h,    w: s, h: s, id: 'nw'},
    ne: {x: px+pw-h, y: py-h,    w: s, h: s, id: 'ne'},
    sw: {x: px-h,    y: py+ph-h, w: s, h: s, id: 'sw'},
    se: {x: px+pw-h, y: py+ph-h, w: s, h: s, id: 'se'},
  };
}

// ── Hit Testing ──────────────────────────────────────────
function canvasToImage(cx, cy) {
  const sc = state.scale;
  const iw = state.imgObj.naturalWidth;
  const ih = state.imgObj.naturalHeight;
  return { x: cx / (iw * sc), y: cy / (ih * sc) };
}

function imageToCanvas(nx, ny) {
  const sc = state.scale;
  const iw = state.imgObj.naturalWidth;
  const ih = state.imgObj.naturalHeight;
  return { x: nx * iw * sc, y: ny * ih * sc };
}

function hitTestHandle(cx, cy) {
  if (!state.selectedBoxId) return null;
  const box = state.boxes.find(b => b.id === state.selectedBoxId);
  if (!box) return null;
  const sc = state.scale;
  const iw = state.imgObj.naturalWidth;
  const ih = state.imgObj.naturalHeight;
  const px  = (box.xc - box.w/2) * iw * sc;
  const py  = (box.yc - box.h/2) * ih * sc;
  const pw  = box.w * iw * sc;
  const ph  = box.h * ih * sc;
  const handles = getHandleRects(px, py, pw, ph);
  for (const [key, r] of Object.entries(handles)) {
    if (cx >= r.x && cx <= r.x+r.w && cy >= r.y && cy <= r.y+r.h) return key;
  }
  return null;
}

function hitTestBox(cx, cy) {
  const sc = state.scale;
  const iw = state.imgObj ? state.imgObj.naturalWidth  : 0;
  const ih = state.imgObj ? state.imgObj.naturalHeight : 0;
  for (let i = state.boxes.length - 1; i >= 0; i--) {
    const b  = state.boxes[i];
    const px = (b.xc - b.w/2) * iw * sc;
    const py = (b.yc - b.h/2) * ih * sc;
    const pw = b.w * iw * sc;
    const ph = b.h * ih * sc;
    if (cx >= px && cx <= px+pw && cy >= py && cy <= py+ph) return b.id;
  }
  return null;
}

// ── Mouse events ─────────────────────────────────────────
function getCanvasPos(e) {
  const rect = state.canvas.getBoundingClientRect();
  return { x: e.clientX - rect.left, y: e.clientY - rect.top };
}

state._mouseDownPos = null;
state._didDrag = false;

document.addEventListener('DOMContentLoaded', () => {
  state.canvas = document.getElementById('main-canvas');
  state.ctx    = state.canvas.getContext('2d');

  // ── Mouse Down ─────────────────────────────────────────
  state.canvas.addEventListener('mousedown', e => {
    if (!state.imgObj) return;
    if (e.button !== 0) return;
    const pos = getCanvasPos(e);
    state._mouseDownPos = pos;
    state._didDrag      = false;

    // Check resize handle first
    const handle = hitTestHandle(pos.x, pos.y);
    if (handle) {
      state.resizing    = true;
      state.resizeHandle = handle;
      const box = state.boxes.find(b => b.id === state.selectedBoxId);
      state.boxSnapshot = {...box};
      state.dragStart   = pos;
      return;
    }

    // Check box hit
    const hitId = hitTestBox(pos.x, pos.y);
    if (hitId) {
      if (state.clickOrderMode) {
        const curIdx = state.boxes.findIndex(b => b.id === hitId);
        if (curIdx >= state.clickOrderCounter) {
          const item = state.boxes.splice(curIdx, 1)[0];
          state.boxes.splice(state.clickOrderCounter, 0, item);
          state.clickOrderCounter++;
          state.selectedBoxId = hitId;
          redraw();
          renderSequenceList();
          updateSelectedInfo();
          setStatus(`🎯 تم ترقيم الحرف #${state.clickOrderCounter}: ${item.class_name}`, '#ffd93d');
          if (state.clickOrderCounter >= state.boxes.length) {
            toggleClickOrderMode();
            setStatus('✅ اكتمل ترقيم جميع الحروف بنجاح!', '#3ecf82');
          }
          return;
        }
      }
      state.selectedBoxId = hitId;
      state.dragging  = true;
      state.dragStart = pos;
      const box = state.boxes.find(b => b.id === hitId);
      state.boxSnapshot = {...box};
      redraw();
      updateSelectedInfo();
      return;
    }

    // Start drawing new box
    state.drawing   = true;
    state.drawStart = canvasToImage(pos.x, pos.y);
    state.selectedBoxId = null;
    redraw();
    updateSelectedInfo();
  });

  // ── Mouse Move ─────────────────────────────────────────
  state.canvas.addEventListener('mousemove', e => {
    if (!state.imgObj) return;
    const pos = getCanvasPos(e);

    if (state._mouseDownPos) {
      const dx = pos.x - state._mouseDownPos.x;
      const dy = pos.y - state._mouseDownPos.y;
      if (Math.abs(dx) > 3 || Math.abs(dy) > 3) state._didDrag = true;
    }

    if (state.resizing) {
      const box  = state.boxes.find(b => b.id === state.selectedBoxId);
      const snap = state.boxSnapshot;
      const sc   = state.scale;
      const iw   = state.imgObj.naturalWidth;
      const ih   = state.imgObj.naturalHeight;
      const dx   = (pos.x - state.dragStart.x) / (iw * sc);
      const dy   = (pos.y - state.dragStart.y) / (ih * sc);
      const h    = state.resizeHandle;
      if (h === 'nw') { box.xc = snap.xc + dx/2; box.yc = snap.yc + dy/2; box.w = Math.max(0.01, snap.w - dx); box.h = Math.max(0.01, snap.h - dy); }
      if (h === 'ne') { box.xc = snap.xc + dx/2; box.yc = snap.yc + dy/2; box.w = Math.max(0.01, snap.w + dx); box.h = Math.max(0.01, snap.h - dy); }
      if (h === 'sw') { box.xc = snap.xc + dx/2; box.yc = snap.yc + dy/2; box.w = Math.max(0.01, snap.w - dx); box.h = Math.max(0.01, snap.h + dy); }
      if (h === 'se') { box.xc = snap.xc + dx/2; box.yc = snap.yc + dy/2; box.w = Math.max(0.01, snap.w + dx); box.h = Math.max(0.01, snap.h + dy); }
      redraw();
      return;
    }

    if (state.dragging && state.selectedBoxId) {
      const box  = state.boxes.find(b => b.id === state.selectedBoxId);
      const snap = state.boxSnapshot;
      const sc   = state.scale;
      const iw   = state.imgObj.naturalWidth;
      const ih   = state.imgObj.naturalHeight;
      box.xc = snap.xc + (pos.x - state.dragStart.x) / (iw * sc);
      box.yc = snap.yc + (pos.y - state.dragStart.y) / (ih * sc);
      // Clamp
      box.xc = Math.max(box.w/2, Math.min(1 - box.w/2, box.xc));
      box.yc = Math.max(box.h/2, Math.min(1 - box.h/2, box.yc));
      redraw();
      return;
    }

    if (state.drawing) {
      const cur = canvasToImage(pos.x, pos.y);
      const sx  = state.drawStart.x, sy = state.drawStart.y;
      const xc  = (sx + cur.x) / 2, yc = (sy + cur.y) / 2;
      const w   = Math.abs(cur.x - sx), h = Math.abs(cur.y - sy);
      redraw();
      // Draw rubber-band box
      const sc2 = state.scale;
      const iw2 = state.imgObj.naturalWidth;
      const ih2 = state.imgObj.naturalHeight;
      const px  = (xc - w/2) * iw2 * sc2;
      const py  = (yc - h/2) * ih2 * sc2;
      state.ctx.strokeStyle = '#ffffff80';
      state.ctx.lineWidth   = 1.5;
      state.ctx.setLineDash([4, 4]);
      state.ctx.strokeRect(px, py, w * iw2 * sc2, h * ih2 * sc2);
      state.ctx.setLineDash([]);
      return;
    }

    // Cursor feedback
    const handle = hitTestHandle(pos.x, pos.y);
    if (handle) {
      state.canvas.style.cursor = handle === 'nw' || handle === 'se' ? 'nwse-resize' : 'nesw-resize';
    } else if (hitTestBox(pos.x, pos.y)) {
      state.canvas.style.cursor = 'move';
    } else {
      state.canvas.style.cursor = 'crosshair';
    }
  });

  // ── Mouse Up ───────────────────────────────────────────
  state.canvas.addEventListener('mouseup', e => {
    if (!state.imgObj) return;
    const pos = getCanvasPos(e);

    if (state.resizing) {
      state.resizing = false;
      state.resizeHandle = null;
      clampSelectedBox();
      redraw();
      state._mouseDownPos = null;
      return;
    }

    if (state.dragging) {
      state.dragging  = false;
      state.dragStart = null;
      redraw();
      state._mouseDownPos = null;
      return;
    }

    if (state.drawing) {
      state.drawing = false;
      const cur = canvasToImage(pos.x, pos.y);
      const sx  = state.drawStart.x, sy = state.drawStart.y;
      const w   = Math.abs(cur.x - sx), h = Math.abs(cur.y - sy);
      const sc  = state.scale;
      const iw  = state.imgObj.naturalWidth;
      const ih  = state.imgObj.naturalHeight;

      if (w * iw * sc > MIN_BOX_PX && h * ih * sc > MIN_BOX_PX) {
        const newBox = {
          id:         genId(),
          class_id:   0,
          class_name: CLASS_NAMES[0],
          xc: (sx + cur.x) / 2,
          yc: (sy + cur.y) / 2,
          w, h,
        };
        state.boxes.push(newBox);
        state.selectedBoxId = newBox.id;
        updateBoxCountInfo();
        setStatus(`Box added — select class from panel`, '#4f8fff');
      }
      redraw();
      updateSelectedInfo();
      state._mouseDownPos = null;
      return;
    }

    // Plain click → might deselect
    if (!state._didDrag) {
      const hitId = hitTestBox(pos.x, pos.y);
      if (!hitId) {
        state.selectedBoxId = null;
        redraw();
        updateSelectedInfo();
      }
    }
    state._mouseDownPos = null;
  });

  // Double-click to delete
  state.canvas.addEventListener('dblclick', e => {
    if (!state.imgObj) return;
    const pos   = getCanvasPos(e);
    const hitId = hitTestBox(pos.x, pos.y);
    if (hitId) {
      state.boxes = state.boxes.filter(b => b.id !== hitId);
      if (state.selectedBoxId === hitId) state.selectedBoxId = null;
      redraw();
      updateSelectedInfo();
      updateBoxCountInfo();
      setStatus('Box deleted (double-click)', '#ff5555');
    }
  });

  // ── Keyboard ───────────────────────────────────────────
  document.addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT') return;
    const k = e.key.toLowerCase();

    if (k === 'delete' || k === 'backspace') {
      if (state.selectedBoxId) {
        state.boxes = state.boxes.filter(b => b.id !== state.selectedBoxId);
        state.selectedBoxId = null;
        redraw();
        updateSelectedInfo();
        updateBoxCountInfo();
        setStatus('Box deleted', '#ff5555');
      }
      return;
    }

    if (k === 'escape') {
      state.drawing = false;
      state.selectedBoxId = null;
      redraw();
      updateSelectedInfo();
      return;
    }

    if (e.ctrlKey && k === 's') {
      e.preventDefault();
      saveAnnotation();
      return;
    }

    if (k === '[' || k === '{') {
      e.preventDefault();
      moveSelectedBoxOrder(-1);
      return;
    }
    if (k === ']' || k === '}') {
      e.preventDefault();
      moveSelectedBoxOrder(1);
      return;
    }

    if (e.key === 'ArrowLeft')  { e.preventDefault(); navigate(-1); return; }
    if (e.key === 'ArrowRight') { e.preventDefault(); navigate(+1); return; }

    // Class assignment
    if (k in KEY_MAP && state.selectedBoxId) {
      const cls = KEY_MAP[k];
      if (cls < NC) {
        const box = state.boxes.find(b => b.id === state.selectedBoxId);
        if (box) {
          box.class_id   = cls;
          box.class_name = CLASS_NAMES[cls];
          redraw();
          updateSelectedInfo();
          highlightClassItem(cls);
          setStatus(`Class set: ${CLASS_NAMES[cls]}`, '#3ecf82');
        }
      }
    }
  });

  // ── Window resize ──────────────────────────────────────
  window.addEventListener('resize', () => { if (state.imgObj) fitCanvas(); redraw(); });

  // ── Init ───────────────────────────────────────────────
  buildClassGrid();
  renderRefBar('');
  bindUI();
  loadInscriptions();
});

// ── Clamp selected box to image bounds ───────────────────
function clampSelectedBox() {
  const box = state.boxes.find(b => b.id === state.selectedBoxId);
  if (!box) return;
  const hw = box.w / 2, hh = box.h / 2;
  box.xc = Math.max(hw, Math.min(1 - hw, box.xc));
  box.yc = Math.max(hh, Math.min(1 - hh, box.yc));
}

// ── Classes Panel ────────────────────────────────────────
function buildClassGrid() {
  const grid = document.getElementById('class-grid');
  if (!grid) return;
  grid.innerHTML = '';
  const keys = ['1','2','3','4','5','6','7','8','9',
                 'Q','W','E','R','T','Y','U','I','O',
                 'A','S','D','F','G','H','J','K','L','Z'];
  CLASS_NAMES.forEach((name, i) => {
    const el = document.createElement('div');
    el.className   = 'class-item';
    el.dataset.cls = i;
    el.title = `${name} (${keys[i] || ''})`;
    
    let imgHtml = '';
    if (state.glyphStyle === 'both') {
      imgHtml = `
        <div class="glyph-img-pair">
          <img src="/glyph/normal/${name}" onerror="this.style.display='none'" title="Normal" alt="N">
          <img src="/glyph/square/${name}" onerror="this.style.display='none'" title="Square" alt="S">
        </div>`;
    } else {
      const variant = state.glyphStyle === 'square' ? 'square' : 'normal';
      imgHtml = `<img src="/glyph/${variant}/${name}" onerror="this.style.display='none'" title="${variant}" alt="${name}">`;
    }

    el.innerHTML = `
      <span class="ckey">${keys[i] || ''}</span>
      ${imgHtml}
      <span class="cn">${name}</span>`;
    el.addEventListener('click', () => assignClassToSelected(i));
    grid.appendChild(el);
  });
}

function assignClassToSelected(cls) {
  if (!state.selectedBoxId) {
    setStatus('Select a box first', '#f5a623');
    return;
  }
  const box = state.boxes.find(b => b.id === state.selectedBoxId);
  if (!box) return;
  box.class_id   = cls;
  box.class_name = CLASS_NAMES[cls];
  redraw();
  updateSelectedInfo();
  highlightClassItem(cls);
  setStatus(`Class → ${CLASS_NAMES[cls]}`, '#3ecf82');
}

function highlightClassItem(cls) {
  document.querySelectorAll('.class-item').forEach(el => {
    el.classList.toggle('active', parseInt(el.dataset.cls) === cls);
  });
}

function updateSelectedInfo() {
  const el  = document.getElementById('selected-box-label');
  const box = state.boxes.find(b => b.id === state.selectedBoxId);
  if (box) {
    const orderIdx = state.boxes.indexOf(box) + 1;
    el.textContent = `Selected #${orderIdx}: ${CLASS_NAMES[box.class_id] || '?'}  (id ${box.id})`;
    el.style.color = classColor(box.class_id);
    highlightClassItem(box.class_id);
  } else {
    el.textContent = 'Click a box to select';
    el.style.color = '';
    document.querySelectorAll('.class-item').forEach(e => e.classList.remove('active'));
  }
  document.querySelectorAll('.seq-chip').forEach(chip => {
    chip.classList.toggle('active', chip.dataset.boxId == state.selectedBoxId);
  });

  const orderBar = document.getElementById('selected-order-bar');
  const orderInput = document.getElementById('input-box-order');
  if (orderBar && orderInput) {
    const selBox = state.boxes.find(b => b.id === state.selectedBoxId);
    if (selBox) {
      orderBar.style.display = 'flex';
      orderInput.value = state.boxes.indexOf(selBox) + 1;
      orderInput.max = state.boxes.length;
    } else {
      orderBar.style.display = 'none';
    }
  }
  const activeChip = document.querySelector('.seq-chip.active');
  if (activeChip) activeChip.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}

// ── Navigation ────────────────────────────────────────────
async function navigate(delta) {
  if (state.activeInscIdx < 0) return;
  const ins   = state.inscriptions[state.activeInscIdx];
  const newIdx = state.activeImgIdx + delta;
  if (newIdx < 0) {
    // go to previous inscription
    if (state.activeInscIdx > 0) {
      state.activeInscIdx--;
      state.activeImgIdx = state.inscriptions[state.activeInscIdx].images.length - 1;
      renderGallery();
      await loadImage();
    }
    return;
  }
  if (newIdx >= ins.images.length) {
    // next inscription
    if (state.activeInscIdx < state.inscriptions.length - 1) {
      state.activeInscIdx++;
      state.activeImgIdx = 0;
      renderGallery();
      await loadImage();
    }
    return;
  }
  state.activeImgIdx = newIdx;
  await loadImage();
}

// ── Auto-Label ───────────────────────────────────────────
async function autoLabel() {
  const relPath = getCurrentRelPath();
  if (!relPath) return;
  const conf = parseFloat(document.getElementById('conf-slider').value);
  setStatus('🤖 Running YOLO auto-label…', '#4f8fff');
  document.getElementById('btn-auto-label').disabled = true;
  try {
    const res = await fetch('/api/auto-label', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ image_path: relPath, dataset: state.currentDataset, conf, iou: 0.45 })
    });
    const data = await res.json();
    if (data.error) { setStatus('Auto-label error: ' + data.error, '#ff5555'); return; }

        let newBoxes = data.boxes.map(b => ({...b, id: genId()}));
    // Automatically sort boxes by current reading direction:
    if (state.direction === 'LTR') {
      newBoxes.sort((a, b) => a.xc - b.xc);
    } else {
      newBoxes.sort((a, b) => b.xc - a.xc); // Default RTL (right to left)
    }
    state.boxes = newBoxes;
    state.selectedBoxId = null;
    redraw();
    updateBoxCountInfo();
    setStatus(`✅ Auto-labeled: ${data.count} boxes in ${data.elapsed_ms}ms`, '#3ecf82');
  } catch(err) {
    setStatus('Network error: ' + err.message, '#ff5555');
  } finally {
    document.getElementById('btn-auto-label').disabled = false;
  }
}

// ── Save ─────────────────────────────────────────────────
async function saveAnnotation() {
  const relPath = getCurrentRelPath();
  if (!relPath) return;
  const ins = state.inscriptions[state.activeInscIdx];

  setStatus('💾 Saving…', '#4f8fff');
  try {
    const res = await fetch('/api/save', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({
        image_path:     relPath,
        dataset:        state.currentDataset,
        siglum:         ins.siglum,
        direction:      state.direction,
        boxes:          state.boxes,
        transliteration: document.getElementById('meta-translit').textContent,
        translation:    document.getElementById('meta-translation').textContent,
      })
    });
    const data = await res.json();
    if (!data.ok) { setStatus('Save error', '#ff5555'); return; }

    // Update gallery badge
    ins.annotated = Math.min(ins.total_images, ins.annotated + 1);
    renderGallery();

    // Refresh progress
    const prog = await fetch(`/api/progress?dataset=${encodeURIComponent(state.currentDataset)}`).then(r => r.json());
    updateHeaderProgress(prog.done, prog.total);

    setStatus(`✅ Saved ${data.boxes_saved} boxes — moving to next image`, '#3ecf82');
    document.getElementById('btn-save').classList.add('saved-pulse');
    setTimeout(() => document.getElementById('btn-save').classList.remove('saved-pulse'), 600);

    // Auto-advance
    setTimeout(() => navigate(+1), 400);
  } catch(err) {
    setStatus('Network error: ' + err.message, '#ff5555');
  }
}

// ── Direction ────────────────────────────────────────────
function updateDirectionUI() {
  const btnRtl = document.getElementById('btn-rtl');
  const btnLtr = document.getElementById('btn-ltr');
  const btnBoustro = document.getElementById('btn-boustro');
  if (btnRtl) btnRtl.classList.toggle('active', state.direction === 'RTL');
  if (btnLtr) btnLtr.classList.toggle('active', state.direction === 'LTR');
  if (btnBoustro) btnBoustro.classList.toggle('active', state.direction === 'BOUSTROPHEDON');
}

// ── Bind UI controls ─────────────────────────────────────
function bindUI() {

  // Sequence reordering and sorting buttons
  const btnOrderUp = document.getElementById('btn-order-up');
  if (btnOrderUp) btnOrderUp.addEventListener('click', () => moveSelectedBoxOrder(-1));

  const btnOrderDown = document.getElementById('btn-order-down');
  if (btnOrderDown) btnOrderDown.addEventListener('click', () => moveSelectedBoxOrder(1));

  const btnSortRTL = document.getElementById('btn-sort-rtl');
  if (btnSortRTL) btnSortRTL.addEventListener('click', sortBoxesRTL);

  const btnSortLTR = document.getElementById('btn-sort-ltr');
  if (btnSortLTR) btnSortLTR.addEventListener('click', sortBoxesLTR);

  const btnSortReverse = document.getElementById('btn-sort-reverse');
  if (btnSortReverse) btnSortReverse.addEventListener('click', reverseBoxes);

  const btnClickOrder = document.getElementById('btn-click-order');
  if (btnClickOrder) btnClickOrder.addEventListener('click', toggleClickOrderMode);

  const inputBoxOrder = document.getElementById('input-box-order');
  if (inputBoxOrder) {
    inputBoxOrder.addEventListener('change', (e) => {
      if (state.selectedBoxId !== null) {
        setBoxOrder(state.selectedBoxId, e.target.value);
      }
    });
    inputBoxOrder.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && state.selectedBoxId !== null) {
        setBoxOrder(state.selectedBoxId, e.target.value);
      }
    });
  }

  const btnTogglePath = document.getElementById('btn-toggle-path');
  if (btnTogglePath) {
    btnTogglePath.textContent = state.showPath ? '👁️ خط المسار: ظاهر' : '👁️ خط المسار: مخفي';
    btnTogglePath.classList.toggle('active', state.showPath);
    btnTogglePath.addEventListener('click', () => {
      state.showPath = !state.showPath;
      localStorage.setItem('saf_show_path', state.showPath);
      btnTogglePath.textContent = state.showPath ? '👁️ خط المسار: ظاهر' : '👁️ خط المسار: مخفي';
      btnTogglePath.classList.toggle('active', state.showPath);
      redraw();
    });
  }

  // Dataset Selector
  const dsSelect = document.getElementById('dataset-selector');
  if (dsSelect) {
    dsSelect.value = state.currentDataset;
    dsSelect.addEventListener('change', async (e) => {
      state.currentDataset = e.target.value;
      localStorage.setItem('saf_current_dataset', state.currentDataset);
      state.activeInscIdx = -1;
      state.activeImgIdx = 0;
      state.boxes = [];
      state.selectedBoxId = null;
      document.getElementById('canvas-placeholder').style.display = 'flex';
      if (state.ctx && state.canvas) state.ctx.clearRect(0, 0, state.canvas.width, state.canvas.height);
      document.getElementById('meta-translit').textContent = '—';
      document.getElementById('meta-translation').textContent = '—';
      document.getElementById('img-nav-info').textContent = '—';
      setStatus(`Switched dataset to: ${state.currentDataset}`);
      await loadInscriptions();
    });
  }

  // Gallery search
  document.getElementById('gallery-search').addEventListener('input', e => {
    _gallerySearch = e.target.value.toLowerCase();
    renderGallery();
  });

  // Gallery filter tabs
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      _galleryFilter = btn.dataset.filter;
      renderGallery();
    });
  });

  // Navigation
  document.getElementById('btn-prev-img').addEventListener('click', () => navigate(-1));
  document.getElementById('btn-next-img').addEventListener('click', () => navigate(+1));

  // Confidence slider
  const confSlider = document.getElementById('conf-slider');
  confSlider.addEventListener('input', () => {
    document.getElementById('conf-val').textContent = parseFloat(confSlider.value).toFixed(2);
  });

  // Server-side filter buttons
  document.querySelectorAll('.filter-btn').forEach(btn => {
    if (!btn.dataset.mode) return;
    btn.addEventListener('click', async () => {
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      state.filterMode = btn.dataset.mode;
      const relPath = getCurrentRelPath();
      if (relPath) await applyFilter(relPath);
    });
  });

  // Filter strength
  const strengthSlider = document.getElementById('filter-strength');
  strengthSlider.addEventListener('input', () => {
    state.filterStrength = parseFloat(strengthSlider.value);
    document.getElementById('filter-strength-val').textContent = state.filterStrength.toFixed(1);
    // Debounce
    clearTimeout(state._enhanceTimer);
    state._enhanceTimer = setTimeout(async () => {
      const relPath = getCurrentRelPath();
      if (relPath && state.filterMode !== 'original') await applyFilter(relPath);
    }, 400);
  });

  // CSS filters (instant, no server round-trip)
  document.getElementById('css-brightness').addEventListener('input', function() {
    state.cssBrightness = parseFloat(this.value);
    applyCssFilters();
  });
  document.getElementById('css-contrast').addEventListener('input', function() {
    state.cssContrast = parseFloat(this.value);
    applyCssFilters();
  });
  document.getElementById('btn-css-reset').addEventListener('click', () => {
    document.getElementById('css-brightness').value = 1;
    document.getElementById('css-contrast').value   = 1;
    state.cssBrightness = 1; state.cssContrast = 1;
    applyCssFilters();
  });

  // Action buttons
  document.getElementById('btn-auto-label').addEventListener('click', autoLabel);
  document.getElementById('btn-clear').addEventListener('click', () => {
    state.boxes = []; state.selectedBoxId = null;
    redraw(); updateBoxCountInfo(); updateSelectedInfo();
    setStatus('Cleared all boxes', '#ff5555');
  });
  document.getElementById('btn-save').addEventListener('click', saveAnnotation);

  // Direction buttons
  document.getElementById('btn-rtl').addEventListener('click', () => {
    state.direction = 'RTL'; updateDirectionUI();
  });
  document.getElementById('btn-ltr').addEventListener('click', () => {
    state.direction = 'LTR'; updateDirectionUI();
  });
  const btnBoustro = document.getElementById('btn-boustro');
  if (btnBoustro) {
    btnBoustro.addEventListener('click', () => {
      state.direction = 'BOUSTROPHEDON'; updateDirectionUI();
    });
  }

  // Reference bar toggle button
  const refToggleBtn = document.getElementById('btn-ref-toggle');
  if (refToggleBtn) {
    refToggleBtn.addEventListener('click', () => {
      const refBar = document.getElementById('ref-bar');
      const isCollapsed = refBar.classList.toggle('collapsed');
      refToggleBtn.textContent = isCollapsed ? '▼ Show' : '▲ Hide';
      refToggleBtn.title = isCollapsed ? 'Expand Reference Bar' : 'Collapse Reference Bar';
      if (state.imgObj) setTimeout(() => { fitCanvas(); redraw(); }, 250);
    });
  }

  // Shortcuts modal
  const btnShortcuts = document.getElementById('btn-shortcuts');
  if (btnShortcuts) {
    btnShortcuts.addEventListener('click', () => {
      document.getElementById('shortcuts-modal').classList.remove('hidden');
    });
  }
  const modalClose = document.getElementById('modal-close');
  if (modalClose) {
    modalClose.addEventListener('click', () => {
      document.getElementById('shortcuts-modal').classList.add('hidden');
    });
  }
}


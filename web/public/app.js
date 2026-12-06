(() => {
  const STORAGE_KEY = 'leafscan_web_history';
  let history = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
  let lang = localStorage.getItem('leafscan_lang') || 'en';
  let threshold = Number(localStorage.getItem('leafscan_threshold') || 65);
  let stream = null;
  let frameTimer = null;
  let stableCount = 0;
  let lastImageDataUrl = null;
  let backendModelReady = false;

  const $ = (id) => document.getElementById(id);

  function t(key) {
    const dict = window.LEAFSCAN_DATA.i18n[lang] || window.LEAFSCAN_DATA.i18n.en;
    return dict[key] || window.LEAFSCAN_DATA.i18n.en[key] || key;
  }

  function applyTranslations() {
    $('t-app-name').textContent = t('app_name');
    $('t-tagline').textContent = t('tagline');
    $('t-nav-home').textContent = t('nav_home');
    $('t-nav-history').textContent = t('nav_history');
    $('t-nav-scan').textContent = t('nav_scan');
    $('t-nav-library').textContent = t('nav_library');
    $('t-nav-profile').textContent = t('nav_profile');
    $('t-scan-leaf').textContent = t('scan_leaf');
    $('t-upload-image').textContent = t('upload_image');
    $('t-health-stats').textContent = t('health_stats');
    $('t-recent-scans').textContent = t('recent_scans');
    $('t-supported-plants').textContent = t('supported_plants');
  }

  function switchView(viewName) {
    document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
    $(`view-${viewName}`).classList.add('active');
    document.querySelectorAll('.nav-btn').forEach((b) => {
      b.classList.toggle('active', b.dataset.view === viewName);
    });
    if (viewName !== 'scan') stopCamera();
  }

  async function checkBackendHealth() {
    const pill = $('backend-pill');
    try {
      const res = await fetch('/api/health');
      const data = await res.json();
      backendModelReady = Boolean(data.model_loaded);
      if (data.model_loaded) {
        pill.textContent = 'AI Model Ready';
        pill.className = 'status-pill green';
      } else {
        pill.textContent = 'Free Local CV Mode';
        pill.className = 'status-pill green';
      }
    } catch {
      backendModelReady = false;
      pill.textContent = 'Free Local CV Mode';
      pill.className = 'status-pill green';
    }
  }

  function renderHome() {
    $('stat-green').textContent = history.filter((h) => h.health_status === 'GREEN').length;
    $('stat-orange').textContent = history.filter((h) => h.health_status === 'ORANGE').length;
    $('stat-red').textContent = history.filter((h) => h.health_status === 'RED').length;
    $('stat-grey').textContent = history.filter((h) => h.health_status === 'GREY').length;

    const recent = $('recent-scans-list');
    if (history.length === 0) {
      recent.innerHTML = '<div class="card muted">No scans yet. Use Scan Leaf or Upload Image to analyze a leaf.</div>';
    } else {
      recent.innerHTML = history.slice(0, 4).map((s, idx) => `
        <div class="card" style="cursor:pointer" data-open-idx="${idx}">
          <strong>${s.plant_name} – ${s.disease_name}</strong>
          <div class="muted">${s.health_status} (${s.confidence_percentage}%) • ${new Date(s.scan_timestamp).toLocaleString()}</div>
        </div>
      `).join('');
      recent.querySelectorAll('[data-open-idx]').forEach((el) => {
        el.addEventListener('click', () => showResult(history[Number(el.dataset.openIdx)]));
      });
    }

    $('supported-plants-chips').innerHTML = window.LEAFSCAN_DATA.plants
      .map((p) => `<span class="chip">🌱 ${p.name}</span>`)
      .join('');
  }

  function evaluateCanvasQuality(ctx, w, h) {
    const img = ctx.getImageData(0, 0, w, h).data;
    let lumaSum = 0;
    let edgeSum = 0;
    let leafPixels = 0;
    const total = w * h;

    for (let i = 0; i < img.length; i += 4) {
      const r = img[i], g = img[i + 1], b = img[i + 2];
      const luma = 0.299 * r + 0.587 * g + 0.114 * b;
      lumaSum += luma;
      if ((g > r * 1.05 && g > b * 1.08 && g > 40) || (g > 60 && r > 60 && b < g * 0.75)) {
        leafPixels++;
      }
      if (i >= 4) {
        const pr = img[i - 4], pg = img[i - 3], pb = img[i - 2];
        const pluma = 0.299 * pr + 0.587 * pg + 0.114 * pb;
        edgeSum += Math.abs(luma - pluma);
      }
    }

    const brightness = lumaSum / total;
    const sharpness = edgeSum / total;
    const leafRatio = leafPixels / total;

    const isDark = brightness < 40;
    const isBlurry = sharpness < 6.0;
    const isLeafDetected = leafRatio >= 0.08;

    let guidanceKey = 'leaf_detected';
    if (!isLeafDetected) guidanceKey = 'pos_leaf';
    else if (isDark) guidanceKey = 'improve_light';
    else if (isBlurry) guidanceKey = 'pos_leaf';
    else if (leafRatio < 0.15) guidanceKey = 'move_closer';

    return { brightness, sharpness, leafRatio, isDark, isBlurry, isLeafDetected, guidanceKey };
  }

  async function startCamera() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false });
      $('camera-video').srcObject = stream;
      stableCount = 0;
      frameTimer = setInterval(checkLiveFrame, 700);
    } catch (err) {
      $('scan-guidance').textContent = `Camera permission denied or unavailable: ${err.message}`;
    }
  }

  function stopCamera() {
    if (frameTimer) { clearInterval(frameTimer); frameTimer = null; }
    if (stream) { stream.getTracks().forEach((tr) => tr.stop()); stream = null; }
  }

  function checkLiveFrame() {
    const video = $('camera-video');
    if (!video.videoWidth) return;
    const canvas = $('frame-canvas');
    canvas.width = 160;
    canvas.height = 120;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, 160, 120);
    const q = evaluateCanvasQuality(ctx, 160, 120);
    $('scan-guidance').textContent = t(q.guidanceKey);
    const ready = q.isLeafDetected && !q.isDark && !q.isBlurry;
    $('scan-frame').classList.toggle('ready', ready);
    $('quality-readout').textContent =
      `Live Quality — Brightness: ${q.brightness.toFixed(0)} | Sharpness: ${q.sharpness.toFixed(1)} | Leaf Ratio: ${(q.leafRatio * 100).toFixed(0)}%`;

    if (ready) {
      stableCount++;
      if ($('chk-auto-capture').checked && stableCount >= 3) {
        stableCount = 0;
        captureFromCamera();
      }
    } else {
      stableCount = 0;
    }
  }

  async function captureFromCamera() {
    const video = $('camera-video');
    if (!video.videoWidth) {
      alert('Start the camera first or upload a leaf image.');
      return;
    }
    const canvas = $('frame-canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0);
    lastImageDataUrl = canvas.toDataURL('image/jpeg', 0.92);
    canvas.toBlob((blob) => analyzeBlob(blob), 'image/jpeg', 0.92);
  }

  async function analyzeFile(file) {
    if (!file) return;
    const dataUrl = await new Promise((resolve) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.readAsDataURL(file);
    });
    lastImageDataUrl = dataUrl;
    await analyzeBlob(file, dataUrl);
  }

  async function analyzeBlob(blob, dataUrlOverride = null) {
    $('scan-guidance').textContent = t('analyzing');
    const imgDataUrl = dataUrlOverride || lastImageDataUrl;

    if (backendModelReady) {
      const form = new FormData();
      form.append('file', blob, 'leaf.jpg');
      const multi = $('chk-multi-leaf').checked;
      const url = `/api/predict?confidence_threshold=${(threshold / 100).toFixed(2)}&multi_leaf=${multi}&include_gradcam=true`;
      try {
        const res = await fetch(url, { method: 'POST', body: form });
        if (res.ok) {
          const data = await res.json();
          const first = data.results[0];
          first.imageDataUrl = imgDataUrl;
          saveAndShow(first);
          return;
        }
      } catch {
        // Fall through to free local CV analysis
      }
    }

    const localResult = await analyzeImageLocally(imgDataUrl);
    saveAndShow(localResult);
  }

  function saveAndShow(scan) {
    history.unshift(scan);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(0, 50)));
    renderHome();
    renderHistory();
    showResult(scan);
  }

  function rgbToHsv(r, g, b) {
    const rf = r / 255, gf = g / 255, bf = b / 255;
    const max = Math.max(rf, gf, bf), min = Math.min(rf, gf, bf);
    const d = max - min;
    let h = 0;
    if (d !== 0) {
      if (max === rf) h = ((gf - bf) / d) % 6;
      else if (max === gf) h = (bf - rf) / d + 2;
      else h = (rf - gf) / d + 4;
      h = Math.round(h * 60);
      if (h < 0) h += 360;
    }
    const s = max === 0 ? 0 : d / max;
    return [h, s, max];
  }

  async function analyzeImageLocally(dataUrl) {
    const imgEl = await new Promise((resolve, reject) => {
      const im = new Image();
      im.onload = () => resolve(im);
      im.onerror = reject;
      im.src = dataUrl;
    });

    const W = 224, H = 224;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(imgEl, 0, 0, W, H);
    const imgData = ctx.getImageData(0, 0, W, H);
    const px = imgData.data;

    // Overlay canvas highlighting suspected affected regions
    const ovCanvas = document.createElement('canvas');
    ovCanvas.width = W;
    ovCanvas.height = H;
    const ovCtx = ovCanvas.getContext('2d');
    ovCtx.drawImage(imgEl, 0, 0, W, H);
    const ovData = ovCtx.getImageData(0, 0, W, H);
    const opx = ovData.data;

    let greenPx = 0, yellowPx = 0, brownPx = 0, rustPx = 0, whiteMildewPx = 0;
    let lumaSum = 0, edgeSum = 0;
    const total = W * H;

    for (let i = 0; i < px.length; i += 4) {
      const r = px[i], g = px[i + 1], b = px[i + 2];
      const luma = 0.299 * r + 0.587 * g + 0.114 * b;
      lumaSum += luma;
      if (i >= 4) {
        const pluma = 0.299 * px[i - 4] + 0.587 * px[i - 3] + 0.114 * px[i - 2];
        edgeSum += Math.abs(luma - pluma);
      }

      const [h, s, v] = rgbToHsv(r, g, b);
      // Healthy chlorophyll green
      if (h >= 65 && h <= 165 && s >= 0.18 && v >= 0.15) {
        greenPx++;
      } else if (h >= 38 && h < 65 && s >= 0.22 && v >= 0.25) {
        // Yellowing / chlorosis
        yellowPx++;
        opx[i] = 255; opx[i + 1] = 190; opx[i + 2] = 0;
      } else if (h >= 12 && h < 38 && s >= 0.28 && v >= 0.12 && v < 0.65) {
        // Brown / rust spots
        if (h >= 15 && s >= 0.45 && v >= 0.35) rustPx++;
        else brownPx++;
        opx[i] = 220; opx[i + 1] = 40; opx[i + 2] = 40;
      } else if (s < 0.15 && v > 0.72 && (i > W * 4 && greenPx > 20)) {
        // Possible powdery white patch inside frame
        whiteMildewPx++;
      }
    }

    ovCtx.putImageData(ovData, 0, 0);
    const overlayDataUrl = ovCanvas.toDataURL('image/png');

    const brightness = lumaSum / total;
    const sharpness = edgeSum / total;
    const foliagePx = greenPx + yellowPx + brownPx + rustPx;
    const foliageRatio = foliagePx / total;

    const selectedPlantName = $('sel-scan-plant').value;
    const plantObj = window.LEAFSCAN_DATA.plants.find((p) => p.name === selectedPlantName);
    const timestamp = new Date().toISOString();

    if (foliageRatio < 0.08 || brightness < 35 || sharpness < 5.0) {
      const reason = foliageRatio < 0.08
        ? 'No recognizable leaf foliage detected in image.'
        : brightness < 35
          ? 'Image is too dark for reliable visual inspection.'
          : 'Image appears too blurry for reliable visual inspection.';
      return {
        plant_name: plantObj ? plantObj.name : 'Unknown',
        scientific_name: plantObj ? plantObj.sci : 'Visual CV Screening',
        disease_name: 'Unknown / Poor Image Quality',
        health_status: 'GREY',
        health_label: 'Unknown',
        confidence_percentage: 0,
        visible_symptoms: [reason],
        treatment_recommendations: ['Capture a sharp, well-lit close-up of a single leaf.'],
        prevention_methods: ['Ensure the leaf fills at least 25% of the frame.'],
        edibility_info: {
          category: plantObj ? plantObj.edibility : 'Edibility unknown',
          consumption_suitability: 'Cannot be confirmed from an image.',
          safety_warning: 'Camera-based analysis cannot confirm food safety, pesticide residues, toxins, or microbial contamination.',
        },
        imageDataUrl: dataUrl,
        scan_timestamp: timestamp,
      };
    }

    const greenShare = greenPx / Math.max(1, foliagePx);
    const yellowShare = yellowPx / Math.max(1, foliagePx);
    const spotShare = (brownPx + rustPx) / Math.max(1, foliagePx);
    const affectedShare = 1.0 - greenShare;

    let status = 'GREEN';
    let label = 'Healthy';
    let condition = 'Healthy Leaf (Visual CV Check)';
    let libDisease = window.LEAFSCAN_DATA.diseases.find((d) => d.id === 'healthy');

    if (spotShare >= 0.14) {
      status = 'RED';
      label = 'Unhealthy';
      if (rustPx > brownPx) {
        condition = 'Suspected Leaf Rust / Orange Pustules';
        libDisease = window.LEAFSCAN_DATA.diseases.find((d) => d.id === 'leaf_rust');
      } else {
        condition = 'Suspected Leaf Spot / Blight Lesions';
        libDisease = window.LEAFSCAN_DATA.diseases.find((d) => d.id === 'leaf_spot');
      }
    } else if (yellowShare >= 0.18 || affectedShare >= 0.20) {
      status = 'ORANGE';
      label = 'Possible Disease / Stress';
      condition = 'Suspected Chlorosis / Nutrient Stress';
      libDisease = window.LEAFSCAN_DATA.diseases.find((d) => d.id === 'nutrient_deficiency');
    }

    const scorePct = Math.round(Math.max(45, Math.min(95, (status === 'GREEN' ? greenShare : Math.min(0.95, 0.55 + affectedShare)) * 100)));

    return {
      plant_name: plantObj ? plantObj.name : 'Unidentified Plant (Visual CV)',
      scientific_name: plantObj ? plantObj.sci : 'Species not selected',
      disease_name: condition,
      health_status: status,
      health_label: label,
      confidence_percentage: scorePct,
      visible_symptoms: [
        `Measured foliage composition — Healthy Green: ${(greenShare * 100).toFixed(1)}%, Yellowing: ${(yellowShare * 100).toFixed(1)}%, Brown/Rust Spots: ${(spotShare * 100).toFixed(1)}%.`,
        libDisease ? libDisease.symptoms : 'Visual color segmentation completed.',
      ],
      treatment_recommendations: [
        libDisease ? `Suggested care (${libDisease.name}): ${libDisease.prevention}` : 'Monitor leaf condition over the next 3-5 days.',
        plantObj ? `Crop care (${plantObj.name}): ${plantObj.care}` : 'Select a plant species in the scanner for crop-specific care notes.',
      ],
      prevention_methods: [
        libDisease ? libDisease.prevention : 'Water at the root zone and maintain good airflow.',
        'Analysis performed via Free Local Computer Vision (HSV color & spot segmentation) — consult an agricultural expert for lab confirmation.',
      ],
      edibility_info: {
        category: plantObj ? plantObj.edibility : 'Edibility unknown',
        consumption_suitability: plantObj
          ? `Cannot be confirmed from an image. ${plantObj.notes}`
          : 'Cannot be confirmed from an image. Select or verify exact botanical species first.',
        safety_warning: 'Camera-based analysis cannot confirm food safety, pesticide residues, toxins, or microbial contamination.',
      },
      imageDataUrl: overlayDataUrl,
      scan_timestamp: timestamp,
    };
  }

  function showResult(scan) {
    const colorMap = { GREEN: 'var(--status-green)', ORANGE: 'var(--status-orange)', RED: 'var(--status-red)', GREY: 'var(--status-grey)' };
    const color = colorMap[scan.health_status] || 'var(--status-grey)';
    const imgSrc = scan.gradcam_base64 ? `data:image/png;base64,${scan.gradcam_base64}` : scan.imageDataUrl;

    $('result-container').innerHTML = `
      <div class="card" style="border-left:6px solid ${color}">
        <h2 style="margin:0;color:${color}">${scan.health_status} – ${scan.health_label}</h2>
        <p style="margin:4px 0 0"><strong>${scan.plant_name}</strong> (<em>${scan.scientific_name}</em>) • ${scan.disease_name}</p>
        <p class="muted">AI Confidence: <strong>${scan.confidence_percentage}%</strong></p>
        ${imgSrc ? `<img src="${imgSrc}" alt="Scanned leaf" style="max-width:100%;max-height:240px;border-radius:12px;margin-top:8px" />` : ''}
      </div>
      <div class="edibility-box">
        <strong>Edibility & Suitability Checker</strong><br/>
        Category: <strong>${scan.edibility_info?.category || 'Edibility unknown'}</strong><br/>
        ${scan.edibility_info?.consumption_suitability || ''}<br/>
        <small><strong>Warning:</strong> ${scan.edibility_info?.safety_warning || 'Camera-based analysis cannot confirm food safety.'}</small>
      </div>
      <div class="card">
        <h4>Visible Symptoms</h4>
        <ul>${(scan.visible_symptoms || []).map((x) => `<li>${x}</li>`).join('')}</ul>
        <h4>Treatment Recommendations</h4>
        <ul>${(scan.treatment_recommendations || []).map((x) => `<li>${x}</li>`).join('')}</ul>
        <h4>Prevention Methods</h4>
        <ul>${(scan.prevention_methods || []).map((x) => `<li>${x}</li>`).join('')}</ul>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px">
          <button class="btn btn-primary" onclick="window.print()">🖨️ Print / Save PDF</button>
          <button class="btn btn-secondary" id="btn-speak-res">🔊 Read Aloud</button>
        </div>
      </div>
    `;
    $('btn-speak-res')?.addEventListener('click', () => {
      if ('speechSynthesis' in window) {
        const u = new SpeechSynthesisUtterance(
          `${scan.plant_name}. Status ${scan.health_label}. Condition ${scan.disease_name}. Confidence ${scan.confidence_percentage} percent.`
        );
        window.speechSynthesis.speak(u);
      }
    });
    switchView('result');
  }

  function renderHistory() {
    const q = $('history-search').value.toLowerCase();
    const st = $('history-filter').value;
    const filtered = history.filter((h) =>
      (st === 'ALL' || h.health_status === st) &&
      (!q || h.plant_name.toLowerCase().includes(q) || h.disease_name.toLowerCase().includes(q))
    );
    $('history-list').innerHTML = filtered.length
      ? filtered.map((s) => `
          <div class="card">
            <strong>${s.plant_name} – ${s.disease_name}</strong>
            <div class="muted">${s.health_status} (${s.confidence_percentage}%) • ${new Date(s.scan_timestamp).toLocaleString()}</div>
          </div>
        `).join('')
      : '<div class="card muted">No matching scans found.</div>';
  }

  function renderLibrary(tab = 'diseases') {
    const el = $('library-content');
    if (tab === 'diseases') {
      el.innerHTML = window.LEAFSCAN_DATA.diseases.map((d) => `
        <div class="card">
          <strong>${d.name}</strong> <span class="muted">(${d.status})</span>
          <p class="muted" style="margin:6px 0 2px"><strong>Symptoms:</strong> ${d.symptoms}</p>
          <p class="muted" style="margin:2px 0"><strong>Causes:</strong> ${d.causes}</p>
          <p class="muted" style="margin:2px 0"><strong>Prevention:</strong> ${d.prevention}</p>
        </div>
      `).join('');
    } else {
      el.innerHTML = window.LEAFSCAN_DATA.plants.map((p) => `
        <div class="card">
          <strong>${p.name}</strong> <em>(${p.sci})</em>
          <p class="muted" style="margin:6px 0 2px"><strong>Edibility:</strong> ${p.edibility} — ${p.notes}</p>
          <p class="muted" style="margin:2px 0"><strong>Care:</strong> ${p.care}</p>
        </div>
      `).join('');
    }
  }

  function addChatMessage(text, isUser) {
    const div = document.createElement('div');
    div.className = `msg ${isUser ? 'user' : 'bot'}`;
    div.textContent = text;
    $('chat-messages').appendChild(div);
    $('chat-messages').scrollTop = $('chat-messages').scrollHeight;
  }

  async function sendChat() {
    const q = $('chat-input').value.trim();
    if (!q) return;
    $('chat-input').value = '';
    addChatMessage(q, true);
    try {
      const res = await fetch('/api/assistant/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: q, language: lang }),
      });
      if (res.ok) {
        const data = await res.json();
        return addChatMessage(`${data.reply}\n\nDisclaimer: ${data.disclaimer}`, false);
      }
    } catch {}
    // Verified local fallback
    const low = q.toLowerCase();
    const plant = window.LEAFSCAN_DATA.plants.find((p) => low.includes(p.name.toLowerCase()));
    if (plant) {
      return addChatMessage(`${plant.name} (${plant.sci})\nEdibility: ${plant.edibility} — ${plant.notes}\nCare: ${plant.care}`, false);
    }
    const dis = window.LEAFSCAN_DATA.diseases.find((d) => low.includes(d.name.toLowerCase()));
    if (dis) {
      return addChatMessage(`${dis.name} (${dis.status})\nSymptoms: ${dis.symptoms}\nPrevention: ${dis.prevention}`, false);
    }
    addChatMessage('Ask about any supported crop (Tomato, Potato, Apple, Mango, Banana, Grape, Rice, Wheat, Maize, Chilli, Cotton, Lemon, Strawberry, Pepper, Cucumber) or leaf disease.', false);
  }

  // Event bindings
  document.querySelectorAll('.nav-btn').forEach((b) => b.addEventListener('click', () => switchView(b.dataset.view)));
  $('btn-home-scan').addEventListener('click', () => switchView('scan'));
  $('btn-assistant-top').addEventListener('click', () => switchView('assistant'));
  $('btn-back-from-result').addEventListener('click', () => switchView('home'));
  $('btn-start-cam').addEventListener('click', startCamera);
  $('btn-capture').addEventListener('click', captureFromCamera);
  $('home-file-input').addEventListener('change', (e) => analyzeFile(e.target.files[0]));
  $('scan-file-input').addEventListener('change', (e) => analyzeFile(e.target.files[0]));
  $('history-search').addEventListener('input', renderHistory);
  $('history-filter').addEventListener('change', renderHistory);
  document.querySelectorAll('.tab-btn').forEach((b) => b.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach((tbtn) => tbtn.classList.remove('active'));
    b.classList.add('active');
    renderLibrary(b.dataset.libTab);
  }));
  $('btn-chat-send').addEventListener('click', sendChat);
  $('chat-input').addEventListener('keydown', (e) => { if (e.key === 'Enter') sendChat(); });
  $('sel-language').value = lang;
  $('sel-language').addEventListener('change', (e) => {
    lang = e.target.value;
    localStorage.setItem('leafscan_lang', lang);
    applyTranslations();
  });
  $('chk-dark-mode').addEventListener('change', (e) => document.body.classList.toggle('dark', e.target.checked));
  $('rng-threshold').value = threshold;
  $('lbl-threshold').textContent = `${threshold}%`;
  $('rng-threshold').addEventListener('input', (e) => {
    threshold = Number(e.target.value);
    $('lbl-threshold').textContent = `${threshold}%`;
    localStorage.setItem('leafscan_threshold', String(threshold));
  });
  $('btn-clear-data').addEventListener('click', () => {
    history = [];
    localStorage.removeItem(STORAGE_KEY);
    renderHome();
    renderHistory();
  });

  window.LEAFSCAN_DATA.plants.forEach((p) => {
    const opt = document.createElement('option');
    opt.value = p.name;
    opt.textContent = p.name;
    $('sel-scan-plant').appendChild(opt);
  });

  applyTranslations();
  renderHome();
  renderHistory();
  renderLibrary('diseases');
  checkBackendHealth();
  addChatMessage('Hello! Ask me about plant diseases, care tips, or edibility.', false);
})();

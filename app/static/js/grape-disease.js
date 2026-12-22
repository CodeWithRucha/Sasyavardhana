/* Grape leaf disease detection page (templates/disease/grape.html).
   Posts a photo to /predict (multipart, field "file") or a camera frame to
   /capture (JSON {image: dataURL}) and renders the JSON response. */
document.addEventListener('DOMContentLoaded', () => {
    const cfg = Object.assign({
        predictUrl: '/predict',
        captureUrl: '/capture',
        productsUrl: '/products',
        shopUrl: '/shop',
        pesticideImgBase: '/static/images/pesticides/'
    }, window.SV_GRAPE || {});

    const $ = (id) => document.getElementById(id);
    const fileInput = $('fileInput');
    const dropzone = $('dropzone');
    const dropzonePrompt = $('dropzonePrompt');
    const previewImage = $('previewImage');
    const analyzeButton = $('analyzeButton');
    const clearButton = $('clearButton');
    const captureButton = $('captureButton');
    const predictButton = $('predictButton');
    const cameraFeed = $('cameraFeed');
    const cameraPlaceholder = $('cameraPlaceholder');
    const canvas = $('canvas');
    const resultMessage = $('resultMessage');
    const diseaseInfo = $('diseaseInfo');

    const resultEmpty = $('resultEmpty');
    const resultLoading = $('resultLoading');
    const resultError = $('resultError');
    const resultCard = $('resultCard');

    // Short descriptions for the four classes the model predicts (app/ml/disease_info.py).
    const descriptions = {
        'Black Rot': 'A fungal disease that causes brown circular leaf spots and shrivelled, mummified berries.',
        'Leaf Blight': 'A leaf disease that causes irregular brown spots with yellow margins and early leaf drop.',
        'ESCA': 'A trunk disease that causes striped leaves, wood discolouration and sudden wilting of shoots.',
        'Healthy': 'No disease detected. The leaf looks healthy.'
    };

    // Pesticide name -> image file in static/images/pesticides/
    const pesticideImages = {
        'Mancozeb': 'Mancozeb.jpg',
        'Myclobutanil': 'myclobutanil.jpg',
        'Captan': 'captain.jpg',
        'Copper Oxychloride': 'Copper Oxychloride.webp',
        'Streptomycin Sulfate': 'Streptomycin Sulfate.jpg',
        'Ranman 400SC': 'Ranman400SC.jpg',
        'Fluazinam': 'Fluazinam.webp',
        'Carbendazim': 'Carbendazim.avif',
        'Manzate': 'Manzate.webp'
    };

    let selectedFile = null;
    let stream = null;
    let busy = false;

    const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));

    /* ---------- view states ---------- */
    function show(el) { el.classList.remove('d-none'); }
    function hide(el) { el.classList.add('d-none'); }

    function showOnly(state) {
        [resultEmpty, resultLoading, resultError, resultCard].forEach(hide);
        show(state);
    }

    function setBusy(on) {
        busy = on;
        analyzeButton.disabled = on || !selectedFile;
        predictButton.disabled = on || !stream;
        captureButton.disabled = on;
        if (on) {
            showOnly(resultLoading);
            hideEcommerceInfo();
        }
    }

    function showError(title, message, kind) {
        resultError.innerHTML = `
            <div class="alert alert-${kind || 'danger'} d-flex gap-3 align-items-start mb-0" role="alert">
                <i class="fas ${kind === 'warning' ? 'fa-triangle-exclamation' : 'fa-circle-exclamation'} mt-1"></i>
                <div>
                    <div class="fw-semibold mb-1">${escapeHtml(title)}</div>
                    <div class="small">${escapeHtml(message || '')}</div>
                </div>
            </div>`;
        resultMessage.textContent = message || title;
        diseaseInfo.innerHTML = '';
        showOnly(resultError);
        hideEcommerceInfo();
    }

    function listHtml(items, icon) {
        if (!items || !items.length) return '<p class="text-muted small mb-0">No information available.</p>';
        return `<ul class="list-unstyled mb-0">${items.map((i) => `
            <li class="d-flex gap-2 mb-1"><i class="fas ${icon} mt-1"></i><span>${escapeHtml(i)}</span></li>`).join('')}</ul>`;
    }

    function renderResult(data) {
        if (data.error) {
            showError('Something went wrong', data.error);
            return;
        }
        if (!data.is_leaf) {
            showError('This does not look like a grape leaf',
                (data.message ? data.message + ' ' : '') + 'Please try a clear photo of a single grape leaf.', 'warning');
            return;
        }

        const name = data.prediction;
        const healthy = name === 'Healthy';
        const pct = Math.max(0, Math.min(100, (Number(data.confidence) || 0) * 100));

        $('resultName').textContent = name;
        const icon = $('resultIcon');
        icon.className = 'sv-feature-icon mb-0' + (healthy ? '' : ' is-amber');
        icon.innerHTML = `<i class="fas ${healthy ? 'fa-circle-check' : 'fa-virus'}"></i>`;

        $('resultConfidenceText').textContent = pct.toFixed(1) + '%';
        const bar = $('resultConfidenceBar');
        bar.setAttribute('aria-valuenow', pct.toFixed(0));
        const fill = bar.querySelector('.progress-bar');
        fill.style.width = pct + '%';
        fill.className = 'progress-bar ' + (pct >= 75 ? 'bg-success' : pct >= 50 ? 'bg-warning' : 'bg-danger');

        $('resultDescription').textContent = descriptions[name] || '';
        $('resultSummary').textContent = data.message || '';
        resultMessage.textContent = data.message || '';

        const info = data.disease_info || {};
        diseaseInfo.innerHTML = `
            <div class="row g-3">
                <div class="col-12 col-md-6">
                    <div class="info-block h-100">
                        <h4 class="h6"><i class="fas fa-stethoscope me-2"></i>${healthy ? 'Signs' : 'Symptoms'}</h4>
                        ${listHtml(info.symptoms, 'fa-circle-dot')}
                    </div>
                </div>
                <div class="col-12 col-md-6">
                    <div class="info-block h-100">
                        <h4 class="h6"><i class="fas fa-shield-halved me-2"></i>Prevention</h4>
                        ${listHtml(info.prevention, 'fa-check')}
                    </div>
                </div>
                <div class="col-12">
                    <div class="info-block">
                        <h4 class="h6"><i class="fas fa-spray-can me-2"></i>${healthy ? 'Preventive sprays' : 'Recommended treatment'}</h4>
                        ${info.pesticides && info.pesticides.length
                            ? `<div class="d-flex flex-wrap gap-2">${info.pesticides.map((p) => `<span class="sv-badge">${escapeHtml(p)}</span>`).join('')}</div>`
                            : '<p class="text-muted small mb-0">No information available.</p>'}
                    </div>
                </div>
            </div>`;

        showOnly(resultCard);
        displayEcommerceInfo(name, info.pesticides || []);
    }

    /* ---------- requests ---------- */
    function send(url, options) {
        setBusy(true);
        fetch(url, options)
            .then((r) => {
                if (!r.ok) throw new Error('Server returned ' + r.status);
                return r.json();
            })
            .then(renderResult)
            .catch((err) => showError('Could not analyse the image', 'Error predicting image: ' + err.message + '. Please try again.'))
            .finally(() => setBusy(false));
    }

    /* ---------- upload / drag and drop ---------- */
    function selectFile(file) {
        if (!file) return;
        if (!/^image\/(png|jpe?g)$/i.test(file.type)) {
            showError('Unsupported file', 'Please choose a JPG or PNG image.', 'warning');
            return;
        }
        selectedFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImage.src = e.target.result;
            show(previewImage);
            hide(dropzonePrompt);
            show(clearButton);
        };
        reader.readAsDataURL(file);
        analyzeButton.disabled = busy;
    }

    function clearFile() {
        selectedFile = null;
        fileInput.value = '';
        previewImage.removeAttribute('src');
        hide(previewImage);
        show(dropzonePrompt);
        hide(clearButton);
        analyzeButton.disabled = true;
    }

    fileInput.addEventListener('change', (e) => selectFile(e.target.files[0]));

    ['dragenter', 'dragover'].forEach((ev) => dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.add('is-dragover');
    }));
    ['dragleave', 'drop'].forEach((ev) => dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.remove('is-dragover');
    }));
    dropzone.addEventListener('drop', (e) => {
        const file = e.dataTransfer && e.dataTransfer.files[0];
        selectFile(file);
    });

    clearButton.addEventListener('click', clearFile);

    analyzeButton.addEventListener('click', () => {
        if (!selectedFile || busy) return;
        const formData = new FormData();
        // Server checks the file extension, so make sure dropped files have a name.
        formData.append('file', selectedFile, selectedFile.name || 'leaf.jpg');
        send(cfg.predictUrl, { method: 'POST', body: formData });
    });

    /* ---------- camera ---------- */
    function stopCamera() {
        if (stream) stream.getTracks().forEach((t) => t.stop());
        stream = null;
        cameraFeed.srcObject = null;
        show(cameraPlaceholder);
        predictButton.disabled = true;
        captureButton.innerHTML = '<i class="fas fa-camera me-1"></i> Open camera';
    }

    captureButton.addEventListener('click', async () => {
        if (stream) { stopCamera(); return; }
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            showError('Camera not available', 'Your browser does not support camera access. Please upload a photo instead.', 'warning');
            return;
        }
        try {
            stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
            cameraFeed.srcObject = stream;
            hide(cameraPlaceholder);
            predictButton.disabled = busy;
            captureButton.innerHTML = '<i class="fas fa-video-slash me-1"></i> Close camera';
        } catch (err) {
            stream = null;
            showError('Could not open the camera', 'Error accessing camera: ' + err.message, 'warning');
        }
    });

    predictButton.addEventListener('click', () => {
        if (!stream || busy || !cameraFeed.videoWidth) return;
        canvas.width = cameraFeed.videoWidth;
        canvas.height = cameraFeed.videoHeight;
        canvas.getContext('2d').drawImage(cameraFeed, 0, 0, canvas.width, canvas.height);
        const imageData = canvas.toDataURL('image/jpeg');
        send(cfg.captureUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: imageData })
        });
    });

    // Turn the camera off when switching back to the upload tab.
    const uploadTab = $('upload-tab');
    if (uploadTab) uploadTab.addEventListener('shown.bs.tab', stopCamera);
    window.addEventListener('pagehide', stopCamera);

    /* ---------- recommended products ---------- */
    function displayEcommerceInfo(disease, pesticides) {
        const ecommerceInfo = $('ecommerceInfo');
        const pesticideOptions = ecommerceInfo.querySelector('.pesticide-options');
        const shopNowButton = $('shopNowButton');

        if (!pesticides.length) { hideEcommerceInfo(); return; }

        pesticideOptions.innerHTML = pesticides.map((p) => {
            const img = pesticideImages[p];
            const href = cfg.productsUrl + '?search=' + encodeURIComponent(p);
            return `
                <div class="col-6 col-md-4 col-lg-3">
                    <div class="pesticide-card sv-card sv-card-hover h-100 p-3 d-flex flex-column">
                        <div class="pesticide-thumb mb-2">
                            ${img
                                ? `<img src="${cfg.pesticideImgBase}${encodeURIComponent(img)}" alt="${escapeHtml(p)}" loading="lazy">`
                                : '<i class="fas fa-spray-can"></i>'}
                        </div>
                        <h4 class="h6 mb-2">${escapeHtml(p)}</h4>
                        <a href="${href}" class="btn btn-sm btn-outline-primary mt-auto view-product">Find in shop</a>
                    </div>
                </div>`;
        }).join('');

        shopNowButton.href = cfg.shopUrl + '?disease=' + encodeURIComponent(disease);
        ecommerceInfo.style.display = 'block';
    }

    function hideEcommerceInfo() {
        $('ecommerceInfo').style.display = 'none';
    }
});

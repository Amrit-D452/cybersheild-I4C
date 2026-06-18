const API_BASE = 'http://127.0.0.1:5000/api';

function escapeHtml(s) {
    if (s == null) return '';
    return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

(function initTheme() {
    const saved = localStorage.getItem('cybershield_theme') || 'dark';
    if (saved === 'light') document.documentElement.classList.add('theme-light');
    document.addEventListener('DOMContentLoaded', () => {
        const btn = document.getElementById('themeToggle');
        if (!btn) return;
        btn.addEventListener('click', () => {
            const isLight = document.documentElement.classList.toggle('theme-light');
            localStorage.setItem('cybershield_theme', isLight ? 'light' : 'dark');
        });
    });
})();

const els = {
    navLinks: document.querySelectorAll('.nav-link'),
    sections: document.querySelectorAll('.section'),
    modelStatus: document.getElementById('modelStatus'),
    statusText: document.querySelector('#modelStatus .status-text'),
    complaintInput: document.getElementById('complaintInput'),
    charCount: document.getElementById('charCount'),
    analyzeBtn: document.getElementById('analyzeBtn'),
    sampleChips: document.querySelectorAll('.chip'),
    uploadZone: document.getElementById('uploadZone'),
    fileInput: document.getElementById('fileInput'),
    browseBtn: document.getElementById('browseBtn'),
    filePreviewContainer: document.getElementById('filePreviewContainer'),
    fileChips: document.getElementById('fileChips'),
    emptyState: document.getElementById('emptyState'),
    loadingState: document.getElementById('loadingState'),
    resultState: document.getElementById('resultState'),
    errorState: document.getElementById('errorState'),
    resultIcon: document.getElementById('resultIcon'),
    resultName: document.getElementById('resultName'),
    confidenceBar: document.getElementById('confidenceBar'),
    confidenceValue: document.getElementById('confidenceValue'),
    riskBadge: document.getElementById('riskBadge'),
    riskScore: document.getElementById('riskScore'),
    predictionsList: document.getElementById('predictionsList'),
    ipcTags: document.getElementById('ipcTags'),
    actionsList: document.getElementById('actionsList'),
    errorMessage: document.getElementById('errorMessage'),
    retryBtn: document.getElementById('retryBtn'),
    historyList: document.getElementById('historyList'),
    clearHistoryBtn: document.getElementById('clearHistoryBtn'),
    categoriesGrid: document.getElementById('categoriesGrid'),
    statModelName: document.getElementById('statModelName'),
    statAccuracy: document.getElementById('statAccuracy'),
    statAccuracyRing: document.querySelector('#statAccuracyRing .ring-progress'),
    statF1: document.getElementById('statF1'),
    statF1Ring: document.querySelector('#statF1Ring .ring-progress'),
    statPrecision: document.getElementById('statPrecision'),
    statPrecisionRing: document.querySelector('#statPrecisionRing .ring-progress'),
    statCategories: document.getElementById('statCategories'),
    statSamples: document.getElementById('statSamples'),
    statFeatures: document.getElementById('statFeatures'),
    comparisonBody: document.getElementById('comparisonBody'),
    feedbackSection: document.getElementById('feedbackSection'),
    feedbackCategorySelect: document.getElementById('feedbackCategorySelect'),
    feedbackText: document.getElementById('feedbackText'),
    refineBtn: document.getElementById('refineBtn'),
    feedbackHint: document.getElementById('feedbackHint'),
    feedbackResult: document.getElementById('feedbackResult'),
    feedbackVerdict: document.getElementById('feedbackVerdict'),
    refinedBar: document.getElementById('refinedBar'),
    refinedConfidenceValue: document.getElementById('refinedConfidenceValue'),
    feedbackMeta: document.getElementById('feedbackMeta'),
    languageSelect: document.getElementById('languageSelect'),
    translationNote: document.getElementById('translationNote'),
    caseReceipt: document.getElementById('caseReceipt'),
    caseReceiptId: document.getElementById('caseReceiptId'),
    copyCaseBtn: document.getElementById('copyCaseBtn'),
    reviewBanner: document.getElementById('reviewBanner'),
    incidentTimeInput: document.getElementById('incidentTimeInput'),
    coOccurringSection: document.getElementById('coOccurringSection'),
    coOccurringList: document.getElementById('coOccurringList'),
    similarCasesSection: document.getElementById('similarCasesSection'),
    similarCasesList: document.getElementById('similarCasesList'),
    micBtn: document.getElementById('micBtn'),
    voiceStatus: document.getElementById('voiceStatus'),
    voiceStopBtn: document.getElementById('voiceStopBtn'),
};

let history = JSON.parse(localStorage.getItem('cybercrime_history')) || [];
let isAnalyzing = false;
let modelStats = null;
let selectedFiles = [];
let lastComplaintText = '';
let lastPrediction = null;
let lastCaseId = null;
let categoriesCache = [];

const sampleComplaints = {
    'financial': "I received a call from someone claiming to be from SBI bank. They said my account was blocked and asked me to share my OTP. I shared 3 OTPs and Rs. 50,000 was debited from my account through UPI.",
    'phishing': "I received an email that looked exactly like it came from HDFC bank asking me to update my account details urgently. The website looked identical to the real one. I entered my login credentials and lost Rs. 25,000.",
    'ransomware': "All files on my company computer and connected drives are encrypted with .locked extension. A message on screen says I need to pay 0.5 Bitcoin to get the decryption key. We cannot access any business documents.",
    'harassment': "Someone is continuously sending me abusive and threatening messages on Instagram from multiple fake accounts. They have sent over 50 messages in the last 2 weeks and are threatening to share my morphed photos.",
    'hacking': "Our company website was hacked and defaced with political messages. The hackers also gained access to our customer database containing personal information. We noticed this yesterday.",
    'identity': "My PAN card details were used to open a fake company and multiple bank accounts. I received income tax notices for transactions worth Rs. 50,00,000 that I never made. Someone has stolen my identity."
};

async function init() {
    setupEventListeners();
    renderHistory();
    await checkHealthAndLoadData();
}

function setupEventListeners() {
    els.navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const targetId = link.getAttribute('data-section');
            els.navLinks.forEach(l => l.classList.remove('active'));
            link.classList.add('active');
            els.sections.forEach(s => s.classList.add('hidden'));
            document.getElementById(targetId).classList.remove('hidden');
        });
    });

    els.complaintInput.addEventListener('input', () => {
        const length = els.complaintInput.value.length;
        els.charCount.textContent = `${length.toLocaleString()} / 10,000`;
        els.analyzeBtn.disabled = length < 10 || isAnalyzing;
    });

    els.sampleChips.forEach(chip => {
        chip.addEventListener('click', () => {
            const key = chip.getAttribute('data-sample');
            els.complaintInput.value = sampleComplaints[key];
            els.complaintInput.dispatchEvent(new Event('input'));
        });
    });

    if (els.uploadZone) {
        els.uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            els.uploadZone.classList.add('dragover');
        });
        els.uploadZone.addEventListener('dragleave', () => {
            els.uploadZone.classList.remove('dragover');
        });
        els.uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            els.uploadZone.classList.remove('dragover');
            if (e.dataTransfer.files) handleFiles(e.dataTransfer.files);
        });
        els.browseBtn.addEventListener('click', () => els.fileInput.click());
        els.fileInput.addEventListener('change', (e) => {
            if (e.target.files) handleFiles(e.target.files);
        });
    }

    els.analyzeBtn.addEventListener('click', analyzeComplaint);
    els.retryBtn.addEventListener('click', analyzeComplaint);

    els.clearHistoryBtn.addEventListener('click', () => {
        if (confirm('Clear all analysis history?')) {
            history = [];
            localStorage.removeItem('cybercrime_history');
            renderHistory();
        }
    });

    if (els.refineBtn) {
        els.refineBtn.addEventListener('click', submitFeedback);
    }
}

function handleFiles(files) {
    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        if (file.size > 50 * 1024 * 1024) {
            alert(`File ${file.name} is too large. Max size is 50MB.`);
            continue;
        }
        selectedFiles.push(file);
    }
    renderFilePreviews();
}

function renderFilePreviews() {
    els.fileChips.innerHTML = '';
    if (selectedFiles.length === 0) {
        els.filePreviewContainer.classList.add('hidden');
        return;
    }
    els.filePreviewContainer.classList.remove('hidden');
    selectedFiles.forEach((file, index) => {
        const chip = document.createElement('div');
        chip.className = 'file-chip';
        const isVideo = file.type.startsWith('video/');
        const icon = isVideo ? '🎥' : '🖼️';
        chip.innerHTML = `
            <span>${icon}</span>
            <span class="file-name" title="${file.name}">${file.name.length > 20 ? file.name.substring(0, 20) + '...' : file.name}</span>
            <button class="remove-file" data-index="${index}">×</button>
        `;
        chip.querySelector('.remove-file').addEventListener('click', (e) => {
            const idx = parseInt(e.target.getAttribute('data-index'));
            selectedFiles.splice(idx, 1);
            renderFilePreviews();
        });
        els.fileChips.appendChild(chip);
    });
}

async function checkHealthAndLoadData() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        const data = await response.json();
        if (data.status === 'healthy' && data.model_loaded) {
            updateStatus('healthy', 'Model Online');
            Promise.all([fetchStats(), fetchCategories(), fetchLanguages()]);
        } else {
            updateStatus('error', 'Model Offline');
        }
    } catch (error) {
        console.error('Health check failed:', error);
        updateStatus('error', 'API Unreachable');
    }
}

async function fetchLanguages() {
    if (!els.languageSelect) return;
    try {
        const res = await fetch(`${API_BASE}/languages`);
        const data = await res.json();
        if (!data.success) return;
        els.languageSelect.innerHTML = '';
        const groups = { auto: [], indian: [], global: [] };
        data.languages.forEach(l => {
            if (groups[l.group]) groups[l.group].push(l);
            else groups.global.push(l);
        });
        groups.auto.forEach(l => {
            const opt = document.createElement('option');
            opt.value = l.code;
            opt.textContent = l.native;
            els.languageSelect.appendChild(opt);
        });
        if (groups.indian.length) {
            const og = document.createElement('optgroup');
            og.label = 'Indian languages';
            groups.indian.sort((a, b) => a.name.localeCompare(b.name)).forEach(l => {
                const opt = document.createElement('option');
                opt.value = l.code;
                opt.textContent = `${l.native} — ${l.name}`;
                og.appendChild(opt);
            });
            els.languageSelect.appendChild(og);
        }
        if (groups.global.length) {
            const og = document.createElement('optgroup');
            og.label = 'Other languages';
            groups.global.sort((a, b) => a.name.localeCompare(b.name)).forEach(l => {
                const opt = document.createElement('option');
                opt.value = l.code;
                opt.textContent = `${l.native} — ${l.name}`;
                og.appendChild(opt);
            });
            els.languageSelect.appendChild(og);
        }
        if (!data.translator_available) {
            els.languageSelect.disabled = true;
            els.languageSelect.title = 'Translator library not installed; non-English text will be analyzed as-is.';
        }
    } catch (e) {
        console.error('Failed to fetch languages:', e);
    }
}

async function fetchStats() {
    try {
        const response = await fetch(`${API_BASE}/stats`);
        const data = await response.json();
        if (data.success) {
            modelStats = data.stats;
            populateStats();
        }
    } catch (error) {
        console.error('Failed to fetch stats:', error);
    }
}

async function fetchCategories() {
    try {
        const response = await fetch(`${API_BASE}/categories`);
        const data = await response.json();
        if (data.success) {
            categoriesCache = data.categories;
            populateCategories(data.categories);
            populateFeedbackCategorySelect(data.categories);
        }
    } catch (error) {
        console.error('Failed to fetch categories:', error);
    }
}

function populateFeedbackCategorySelect(categories) {
    if (!els.feedbackCategorySelect) return;
    els.feedbackCategorySelect.innerHTML = '<option value="">— Keep current / not sure —</option>';
    categories
        .slice()
        .sort((a, b) => a.name.localeCompare(b.name))
        .forEach(cat => {
            const opt = document.createElement('option');
            opt.value = cat.name;
            opt.textContent = `${cat.icon}  ${cat.name}`;
            els.feedbackCategorySelect.appendChild(opt);
        });
}

async function analyzeComplaint() {
    const text = els.complaintInput.value.trim();
    if (text.length < 10 || isAnalyzing) return;

    isAnalyzing = true;
    els.analyzeBtn.disabled = true;
    els.analyzeBtn.querySelector('span').textContent = 'Analyzing...';

    showPanel('loading');

    if (els.incidentTimeInput && !els.incidentTimeInput.value) {
        els.incidentTimeInput.focus();
        els.incidentTimeInput.reportValidity ? els.incidentTimeInput.reportValidity() : alert('Please tell us when the incident happened.');
        isAnalyzing = false;
        els.analyzeBtn.disabled = false;
        els.analyzeBtn.querySelector('span').textContent = 'Analyze Complaint';
        showPanel('empty');
        return;
    }

    try {
        const formData = new FormData();
        formData.append('complaint', text);
        const lang = els.languageSelect ? els.languageSelect.value : 'auto';
        formData.append('language', lang || 'auto');
        if (els.incidentTimeInput && els.incidentTimeInput.value) {
            formData.append('incident_time', els.incidentTimeInput.value);
        }
        const intake = gatherIntake();
        Object.entries(intake).forEach(([k, v]) => { if (v) formData.append(k, v); });
        selectedFiles.forEach(file => formData.append('evidence', file));

        const response = await fetch(`${API_BASE}/predict`, { method: 'POST', body: formData });
        const data = await response.json();

        if (data.success) {
            lastComplaintText = text;
            lastPrediction = data.prediction;
            lastCaseId = data.case_id || null;
            displayResults(data.prediction);
            addToHistory(text, data.prediction);
            showPanel('result');
            resetFeedbackPanel();
        } else {
            throw new Error(data.error || 'Unknown error occurred');
        }
    } catch (error) {
        console.error('Analysis failed:', error);
        els.errorMessage.textContent = error.message === 'Failed to fetch'
            ? 'Cannot reach the server. Is the Flask API running?'
            : error.message;
        showPanel('error');
    } finally {
        isAnalyzing = false;
        els.analyzeBtn.disabled = false;
        els.analyzeBtn.querySelector('span').textContent = 'Analyze Complaint';
    }
}

async function submitFeedback() {
    if (!lastComplaintText) {
        setFeedbackHint('Analyze a complaint first.', true);
        return;
    }
    const suggested = els.feedbackCategorySelect.value;
    const extra = els.feedbackText.value.trim();
    if (!suggested && !extra) {
        setFeedbackHint('Pick a category or add some context.', true);
        return;
    }
    setFeedbackHint('Reassessing...', false);
    els.refineBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/refine`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                complaint: lastComplaintText,
                suggested_category: suggested || null,
                additional_context: extra || null,
                language: (els.languageSelect ? els.languageSelect.value : 'auto') || 'auto',
                case_id: lastCaseId,
            }),
        });
        const data = await response.json();
        if (!data.success) throw new Error(data.error || 'Refine failed');

        renderRefined(data.refined_prediction);
        setFeedbackHint('', false);
    } catch (e) {
        setFeedbackHint(e.message || 'Could not refine', true);
    } finally {
        els.refineBtn.disabled = false;
    }
}

function setFeedbackHint(msg, isError) {
    els.feedbackHint.textContent = msg;
    els.feedbackHint.style.color = isError ? '#f87171' : 'var(--text-muted)';
}

function resetFeedbackPanel() {
    els.feedbackCategorySelect.value = '';
    els.feedbackText.value = '';
    els.feedbackResult.classList.add('hidden');
    setFeedbackHint('', false);
}

function renderRefined(refined) {
    els.feedbackResult.classList.remove('hidden');

    const confPercent = (refined.confidence * 100).toFixed(1);
    els.refinedConfidenceValue.textContent = `${confPercent}%`;
    setTimeout(() => { els.refinedBar.style.width = `${confPercent}%`; }, 50);

    let verdict;
    if (refined.user_override) {
        if (refined.agreement_with_model) {
            verdict = `<strong>Updated:</strong> ${refined.icon} ${refined.category} — the model agrees with your correction.`;
        } else {
            verdict = `<strong>Updated:</strong> ${refined.icon} ${refined.category} — model would have said <em>${refined.model_top.category}</em> (${(refined.model_top.confidence * 100).toFixed(0)}%), but we've weighted your input in.`;
        }
    } else {
        verdict = `<strong>Refined:</strong> ${refined.icon} ${refined.category} — based on the extra context.`;
    }
    els.feedbackVerdict.innerHTML = verdict;

    const r = refined.risk_assessment;
    let metaParts = [`Risk: <span style="color:${r.color}">${r.level}</span> (score ${r.score})`];
    if (refined.original_suggested_probability !== null && refined.original_suggested_probability !== undefined) {
        metaParts.push(`Model probability for your suggested category was ${(refined.original_suggested_probability * 100).toFixed(0)}%`);
    }
    els.feedbackMeta.innerHTML = metaParts.join(' · ');

    if (refined.user_override) {
        const confPercent = (refined.confidence * 100).toFixed(1);
        els.confidenceValue.textContent = `${confPercent}%`;
        els.confidenceBar.style.width = `${confPercent}%`;
        els.resultIcon.textContent = refined.icon;
        els.resultName.textContent = refined.category;

        els.riskBadge.style.backgroundColor = `${r.color}1a`;
        els.riskBadge.style.color = r.color;
        els.riskBadge.style.borderColor = `${r.color}4d`;
        els.riskBadge.querySelector('.risk-dot').style.backgroundColor = r.color;
        els.riskBadge.querySelector('.risk-dot').style.boxShadow = `0 0 8px ${r.color}`;
        els.riskBadge.querySelector('.risk-text').textContent = r.level;
        els.riskScore.textContent = `Score: ${r.score}`;

        els.ipcTags.innerHTML = '';
        (refined.ipc_sections || []).forEach(ipc => {
            const span = document.createElement('span');
            span.className = 'ipc-tag';
            span.textContent = ipc;
            els.ipcTags.appendChild(span);
        });

        els.actionsList.innerHTML = '';
        (refined.recommended_actions || []).forEach(action => {
            const li = document.createElement('li');
            if (action.includes(':')) {
                const parts = action.split(':');
                li.innerHTML = `<strong>${parts[0]}:</strong>${parts.slice(1).join(':')}`;
            } else {
                li.textContent = action;
            }
            els.actionsList.appendChild(li);
        });
    }
}

function updateStatus(state, text) {
    els.modelStatus.className = `status-badge ${state}`;
    els.statusText.textContent = text;
}

function showPanel(panelName) {
    els.emptyState.classList.add('hidden');
    els.loadingState.classList.add('hidden');
    els.resultState.classList.add('hidden');
    els.errorState.classList.add('hidden');

    switch (panelName) {
        case 'empty': els.emptyState.classList.remove('hidden'); break;
        case 'loading': els.loadingState.classList.remove('hidden'); break;
        case 'result': els.resultState.classList.remove('hidden'); break;
        case 'error': els.errorState.classList.remove('hidden'); break;
    }
}

function displayResults(prediction) {
    const urgencyBanner = document.getElementById('urgencyBanner');
    const urgencyText = document.getElementById('urgencyBannerText');
    const urgencyIcon = document.getElementById('urgencyBannerIcon');
    if (urgencyBanner && urgencyText && prediction.incident && prediction.incident.message) {
        urgencyBanner.classList.remove('hidden', 'urgency-golden', 'urgency-urgent', 'urgency-delayed', 'urgency-future');
        urgencyBanner.classList.add('urgency-' + (prediction.incident.tier || 'unknown'));
        const icons = { golden: '✓', urgent: '⚠', delayed: '⏱', future: '?', unknown: 'ⓘ' };
        if (urgencyIcon) urgencyIcon.textContent = icons[prediction.incident.tier] || '⏱';
        urgencyText.innerHTML = `<strong>${escapeHtml(({golden:'Within 24h window',urgent:'24-72h window',delayed:'Past 72h',future:'Future date',unknown:'Time not given'})[prediction.incident.tier] || 'Reporting time')}</strong><br>${escapeHtml(prediction.incident.message)}`;
    } else if (urgencyBanner) {
        urgencyBanner.classList.add('hidden');
    }

    if (els.caseReceipt && lastCaseId) {
        els.caseReceipt.classList.remove('hidden');
        els.caseReceiptId.textContent = lastCaseId;
    } else if (els.caseReceipt) {
        els.caseReceipt.classList.add('hidden');
    }

    const txnPanel = document.getElementById('txnRequired');
    if (txnPanel) {
        if (prediction.needs_txn_details && !prediction.intake_complete) {
            txnPanel.classList.remove('hidden');
            const hint = document.getElementById('txnHint');
            if (hint) { hint.textContent = ''; }
            const btn = document.getElementById('submitTxnBtn');
            if (btn) btn.disabled = false;
        } else {
            txnPanel.classList.add('hidden');
        }
    }

    if (els.reviewBanner) {
        els.reviewBanner.classList.toggle('hidden', !prediction.needs_review);
    }

    if (els.coOccurringSection && els.coOccurringList) {
        const co = prediction.co_occurring_categories || [];
        if (co.length) {
            els.coOccurringSection.classList.remove('hidden');
            els.coOccurringList.innerHTML = '';
            co.forEach(c => {
                const span = document.createElement('span');
                span.className = 'cooccur-tag';
                span.innerHTML = `${c.icon} ${escapeHtml(c.category)} <span class="cooccur-prob">${(c.confidence * 100).toFixed(0)}%</span>`;
                els.coOccurringList.appendChild(span);
            });
        } else {
            els.coOccurringSection.classList.add('hidden');
        }
    }

    if (els.similarCasesSection && els.similarCasesList) {
        const sim = prediction.similar_cases || [];
        if (sim.length) {
            els.similarCasesSection.classList.remove('hidden');
            els.similarCasesList.innerHTML = '';
            sim.forEach(s => {
                const div = document.createElement('div');
                div.className = 'similar-item';
                const sourceLabel = s.source === 'curated' ? 'curated' : 'past case';
                div.innerHTML = `
                    <div class="similar-item-head">
                        <span class="similar-item-cat">${escapeHtml(s.category)}</span>
                        <span class="similar-item-meta">
                            <span class="similar-source-${s.source}">${sourceLabel}</span>
                            <span>${(s.similarity * 100).toFixed(0)}% match</span>
                        </span>
                    </div>
                    <div class="similar-item-snippet">"${escapeHtml(s.snippet)}"</div>
                `;
                els.similarCasesList.appendChild(div);
            });
        } else {
            els.similarCasesSection.classList.add('hidden');
        }
    }

    if (els.translationNote) {
        const lang = prediction.language;
        if (lang && lang.translated && lang.translated_text) {
            els.translationNote.classList.remove('hidden');
            els.translationNote.innerHTML = `
                <strong>Translated for analysis</strong> — your complaint was translated to English before being categorized.
                <span class="tn-text">${escapeHtml(lang.translated_text)}</span>
            `;
        } else if (lang && lang.warning) {
            els.translationNote.classList.remove('hidden');
            els.translationNote.innerHTML = `<strong>Note:</strong> ${escapeHtml(lang.warning)}`;
        } else {
            els.translationNote.classList.add('hidden');
            els.translationNote.innerHTML = '';
        }
    }

    els.resultIcon.textContent = prediction.icon;
    els.resultName.textContent = prediction.category;

    const confPercent = (prediction.confidence * 100).toFixed(1);
    els.confidenceValue.textContent = `${confPercent}%`;
    setTimeout(() => { els.confidenceBar.style.width = `${confPercent}%`; }, 100);

    const risk = prediction.risk_assessment;
    els.riskBadge.style.backgroundColor = `${risk.color}1a`;
    els.riskBadge.style.color = risk.color;
    els.riskBadge.style.borderColor = `${risk.color}4d`;
    els.riskBadge.querySelector('.risk-dot').style.backgroundColor = risk.color;
    els.riskBadge.querySelector('.risk-dot').style.boxShadow = `0 0 8px ${risk.color}`;
    els.riskBadge.querySelector('.risk-text').textContent = risk.level;
    els.riskScore.textContent = `Score: ${risk.score}`;

    els.predictionsList.innerHTML = '';
    prediction.top_predictions.forEach(p => {
        if (p.category === prediction.category) return;
        const div = document.createElement('div');
        div.className = 'prediction-item';
        div.innerHTML = `
            <div class="prediction-info">
                <span>${p.icon}</span>
                <span>${p.category}</span>
            </div>
            <span class="prediction-score">${(p.confidence * 100).toFixed(1)}%</span>
        `;
        els.predictionsList.appendChild(div);
    });

    els.ipcTags.innerHTML = '';
    if (prediction.ipc_sections && prediction.ipc_sections.length > 0) {
        prediction.ipc_sections.forEach(ipc => {
            const span = document.createElement('span');
            span.className = 'ipc-tag';
            span.textContent = ipc;
            els.ipcTags.appendChild(span);
        });
    } else {
        els.ipcTags.innerHTML = '<span class="text-muted">No specific IPC mapping available</span>';
    }

    els.actionsList.innerHTML = '';
    if (prediction.recommended_actions && prediction.recommended_actions.length > 0) {
        prediction.recommended_actions.forEach(action => {
            const li = document.createElement('li');
            if (action.includes(':')) {
                const parts = action.split(':');
                li.innerHTML = `<strong>${parts[0]}:</strong>${parts.slice(1).join(':')}`;
            } else {
                li.textContent = action;
            }
            els.actionsList.appendChild(li);
        });
    }

    if (prediction.evidence_files && prediction.evidence_files.length > 0) {
        const li = document.createElement('li');
        li.innerHTML = `<strong>Evidence Saved:</strong> ${prediction.evidence_files.length} file(s) attached securely.`;
        els.actionsList.appendChild(li);
        selectedFiles = [];
        renderFilePreviews();
    }
}

function addToHistory(text, prediction) {
    const item = {
        id: Date.now(),
        text: text,
        category: prediction.category,
        confidence: prediction.confidence,
        risk: prediction.risk_assessment,
        timestamp: new Date().toISOString()
    };
    history.unshift(item);
    if (history.length > 10) history.pop();
    localStorage.setItem('cybercrime_history', JSON.stringify(history));
    renderHistory();
}

function renderHistory() {
    if (history.length === 0) {
        els.historyList.innerHTML = '<p class="history-empty">Nothing yet. Submit a complaint above and it\'ll show up here.</p>';
        return;
    }
    els.historyList.innerHTML = '';
    history.forEach(item => {
        const div = document.createElement('div');
        div.className = 'history-item';
        const riskColor = item.risk.color;
        const date = new Date(item.timestamp).toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
        div.innerHTML = `
            <div class="history-item-main">
                <span class="history-cat">${item.category}</span>
                <span class="history-text">"${item.text}"</span>
            </div>
            <div class="history-meta">
                <span class="history-conf">${(item.confidence * 100).toFixed(0)}%</span>
                <span class="history-risk" style="background: ${riskColor}1a; color: ${riskColor}; border: 1px solid ${riskColor}4d;">
                    ${item.risk.level}
                </span>
            </div>
        `;
        div.addEventListener('click', () => {
            els.complaintInput.value = item.text;
            els.complaintInput.dispatchEvent(new Event('input'));
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
        els.historyList.appendChild(div);
    });
}

function populateCategories(categories) {
    els.categoriesGrid.innerHTML = '';
    categories.forEach(cat => {
        const div = document.createElement('div');
        div.className = 'category-card';
        div.innerHTML = `
            <div class="category-icon">${cat.icon}</div>
            <h3 class="category-title">${cat.name}</h3>
            <p class="category-desc">${cat.description}</p>
            <div class="ipc-tags">
                ${cat.ipc_sections.map(ipc => `<span class="ipc-tag">${ipc}</span>`).join('')}
            </div>
        `;
        els.categoriesGrid.appendChild(div);
    });
}

function populateStats() {
    if (!modelStats) return;
    els.statModelName.textContent = modelStats.model_name;
    setRingProgress(els.statAccuracyRing, els.statAccuracy, modelStats.accuracy);
    setRingProgress(els.statF1Ring, els.statF1, modelStats.f1_score);
    setRingProgress(els.statPrecisionRing, els.statPrecision, modelStats.precision);
    els.statCategories.textContent = modelStats.num_categories;
    els.statSamples.textContent = modelStats.training_samples.toLocaleString();
    els.statFeatures.textContent = modelStats.tfidf_features.toLocaleString();
    els.comparisonBody.innerHTML = '';
    if (modelStats.all_models) {
        const sortedModels = Object.entries(modelStats.all_models)
            .sort((a, b) => b[1].f1_weighted - a[1].f1_weighted);
        sortedModels.forEach(([name, metrics]) => {
            const isActive = name === modelStats.model_name;
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${name}</td>
                <td>${(metrics.accuracy * 100).toFixed(2)}%</td>
                <td>${(metrics.f1_weighted * 100).toFixed(2)}%</td>
                <td>${(metrics.precision * 100).toFixed(2)}%</td>
                <td>${(metrics.recall * 100).toFixed(2)}%</td>
                <td class="${isActive ? 'td-active' : 'text-muted'}">
                    ${isActive ? '<span class="status-dot" style="background:#22c55e;box-shadow:0 0 8px #22c55e"></span> Active' : '-'}
                </td>
            `;
            els.comparisonBody.appendChild(tr);
        });
    }
}

function setRingProgress(ringElement, textElement, value) {
    const percent = value * 100;
    textElement.textContent = `${percent.toFixed(1)}%`;
    const circumference = 263.9;
    const offset = circumference - (percent / 100) * circumference;
    setTimeout(() => { ringElement.style.strokeDashoffset = offset; }, 500);
}

document.addEventListener('DOMContentLoaded', init);

const vfState = {
    overall_rating: null,
    category_correct: null,
    helpfulness: null,
    clarity: null,
    would_recommend: null,
};

function vfSetupOnce() {
    if (vfSetupOnce.done) return;
    vfSetupOnce.done = true;

    document.querySelectorAll('.vf-stars').forEach(group => {
        const name = group.getAttribute('data-name');
        const stars = group.querySelectorAll('.vf-star');
        stars.forEach(star => {
            const val = parseInt(star.getAttribute('data-value'), 10);
            star.addEventListener('mouseenter', () => {
                stars.forEach(s => s.classList.toggle('hover-active', parseInt(s.getAttribute('data-value'), 10) <= val));
            });
            star.addEventListener('mouseleave', () => {
                stars.forEach(s => s.classList.remove('hover-active'));
            });
            star.addEventListener('click', () => {
                vfState[name] = val;
                stars.forEach(s => s.classList.toggle('active', parseInt(s.getAttribute('data-value'), 10) <= val));
                vfUpdateSubmitState();
            });
        });
    });

    document.querySelectorAll('.vf-segmented').forEach(group => {
        const name = group.getAttribute('data-name');
        group.querySelectorAll('.vf-seg').forEach(btn => {
            btn.addEventListener('click', () => {
                const v = btn.getAttribute('data-value');
                vfState[name] = v;
                group.querySelectorAll('.vf-seg').forEach(b => b.classList.toggle('active', b === btn));
            });
        });
    });

    const anonCheckbox = document.getElementById('vfAnonymous');
    const contactWrap = document.getElementById('vfContactWrap');
    anonCheckbox.addEventListener('change', () => {
        contactWrap.classList.toggle('hidden', anonCheckbox.checked);
    });

    document.getElementById('vfSubmitBtn').addEventListener('click', vfSubmit);
}

function vfUpdateSubmitState() {
    const btn = document.getElementById('vfSubmitBtn');
    if (btn) btn.disabled = !vfState.overall_rating;
}

function vfReset() {
    Object.keys(vfState).forEach(k => { vfState[k] = null; });
    document.querySelectorAll('.vf-star').forEach(s => s.classList.remove('active', 'hover-active'));
    document.querySelectorAll('.vf-seg').forEach(s => s.classList.remove('active'));
    const c = document.getElementById('vfComments'); if (c) c.value = '';
    const a = document.getElementById('vfAnonymous'); if (a) { a.checked = true; }
    const cw = document.getElementById('vfContactWrap'); if (cw) cw.classList.add('hidden');
    const ci = document.getElementById('vfContact'); if (ci) ci.value = '';
    const thanks = document.getElementById('vfThanks'); if (thanks) thanks.classList.add('hidden');
    const controls = document.querySelector('.vf-controls'); if (controls) controls.classList.remove('hidden');
    vfUpdateSubmitState();
    vfSetHint('', false);
}

function vfSetHint(msg, isError) {
    const el = document.getElementById('vfHint');
    if (!el) return;
    el.textContent = msg;
    el.style.color = isError ? '#f87171' : 'var(--text-muted)';
}

async function vfSubmit() {
    if (!vfState.overall_rating) {
        vfSetHint('Please give an overall rating first.', true);
        return;
    }
    const anonymous = document.getElementById('vfAnonymous').checked;
    const contact = anonymous ? '' : document.getElementById('vfContact').value.trim();
    const payload = {
        case_id: lastCaseId,
        predicted_category: lastPrediction ? lastPrediction.category : null,
        overall_rating: vfState.overall_rating,
        category_correct: vfState.category_correct,
        helpfulness: vfState.helpfulness,
        clarity: vfState.clarity,
        would_recommend: vfState.would_recommend,
        comments: document.getElementById('vfComments').value.trim(),
        anonymous: anonymous,
        contact: contact,
    };

    const btn = document.getElementById('vfSubmitBtn');
    btn.disabled = true;
    vfSetHint('Submitting...', false);

    try {
        const res = await fetch(`${API_BASE}/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!data.success) throw new Error(data.error || 'Could not submit feedback');
        document.querySelector('.vf-controls').classList.add('hidden');
        document.getElementById('vfThanks').classList.remove('hidden');
        vfSetHint('', false);
    } catch (e) {
        vfSetHint(e.message || 'Submission failed', true);
        btn.disabled = false;
    }
}

async function renderMatchingCluster() {
    const slot = document.getElementById('matchingClusterSlot');
    if (!slot || !lastCaseId) return;
    slot.innerHTML = '';
    try {
        const r = await fetch(`${API_BASE}/case/${encodeURIComponent(lastCaseId)}/cluster`);
        const d = await r.json();
        if (!d.success || !d.cluster) return;
        const cl = d.cluster;
        slot.innerHTML = `
            <div class="matching-cluster-banner">
                <h4>🔗 Your complaint matches a recurring pattern</h4>
                <p>This complaint clustered with <strong>${cl.size - 1}</strong> other ${cl.size - 1 === 1 ? 'complaint' : 'complaints'} in the same category at <strong>${(cl.avg_similarity * 100).toFixed(0)}%</strong> avg similarity. Officers can investigate it as part of a wider pattern, which improves recovery odds for everyone in the group.</p>
                <a href="/clusters?category=${encodeURIComponent(cl.category)}">See all ${cl.size} cases in this cluster →</a>
            </div>
        `;
    } catch (e) { console.error('cluster fetch:', e); }
}

const _origDisplayResults = displayResults;
displayResults = function(prediction) {
    _origDisplayResults(prediction);
    vfSetupOnce();
    vfReset();
    if (prediction && prediction.category) renderAwarenessForCategory(prediction.category);
    renderMatchingCluster();
};

if (els.copyCaseBtn) {
    els.copyCaseBtn.addEventListener('click', async () => {
        if (!lastCaseId) return;
        try {
            await navigator.clipboard.writeText(lastCaseId);
            const orig = els.copyCaseBtn.textContent;
            els.copyCaseBtn.textContent = 'Copied!';
            setTimeout(() => { els.copyCaseBtn.textContent = orig; }, 1500);
        } catch (e) { console.error(e); }
    });
}

const VOICE_LANG_MAP = {
    'auto': 'en-IN', 'en': 'en-IN', 'hi': 'hi-IN', 'bn': 'bn-IN',
    'ta': 'ta-IN', 'te': 'te-IN', 'mr': 'mr-IN', 'gu': 'gu-IN',
    'kn': 'kn-IN', 'ml': 'ml-IN', 'pa': 'pa-IN', 'or': 'or-IN',
    'as': 'as-IN', 'ur': 'ur-IN', 'ne': 'ne-NP', 'si': 'si-LK',
    'es': 'es-ES', 'fr': 'fr-FR', 'de': 'de-DE', 'pt': 'pt-PT',
    'ru': 'ru-RU', 'zh-CN': 'zh-CN', 'ja': 'ja-JP', 'ko': 'ko-KR',
    'ar': 'ar-SA', 'fa': 'fa-IR', 'tr': 'tr-TR', 'it': 'it-IT',
    'id': 'id-ID', 'vi': 'vi-VN', 'th': 'th-TH', 'sw': 'sw-KE', 'nl': 'nl-NL',
};

let recognition = null;
let voiceBaseLength = 0;

function setupVoice() {
    if (!els.micBtn) return;
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
        els.micBtn.title = 'Voice input not supported in this browser. Try Chrome or Edge.';
        els.micBtn.addEventListener('click', () => {
            alert('Voice input is not supported in this browser. Please use Chrome, Edge, or Safari.');
        });
        return;
    }

    function startListening() {
        const langCode = (els.languageSelect && els.languageSelect.value) || 'auto';
        recognition = new SR();
        recognition.lang = VOICE_LANG_MAP[langCode] || 'en-IN';
        recognition.continuous = true;
        recognition.interimResults = true;
        voiceBaseLength = els.complaintInput.value.length;
        if (voiceBaseLength > 0 && !els.complaintInput.value.endsWith(' ')) {
            els.complaintInput.value += ' ';
            voiceBaseLength++;
        }

        recognition.onresult = (evt) => {
            let finalTxt = '';
            let interim = '';
            for (let i = evt.resultIndex; i < evt.results.length; i++) {
                const r = evt.results[i];
                if (r.isFinal) finalTxt += r[0].transcript;
                else interim += r[0].transcript;
            }
            const base = els.complaintInput.value.substring(0, voiceBaseLength);
            els.complaintInput.value = base + finalTxt + interim;
            if (finalTxt) voiceBaseLength = (base + finalTxt).length;
            els.complaintInput.dispatchEvent(new Event('input'));
        };

        recognition.onerror = (evt) => {
            console.warn('Speech error:', evt.error);
            const statusText = els.voiceStatus.querySelector('.voice-status-text');
            if (evt.error === 'not-allowed') {
                statusText.textContent = 'Microphone permission denied.';
            } else if (evt.error === 'no-speech') {
                statusText.textContent = 'No speech detected. Try again.';
            } else {
                statusText.textContent = `Error: ${evt.error}`;
            }
            stopListening();
        };

        recognition.onend = () => {
            if (els.micBtn.classList.contains('recording')) stopListening();
        };

        try {
            recognition.start();
            els.micBtn.classList.add('recording');
            els.voiceStatus.classList.remove('hidden');
            els.voiceStatus.querySelector('.voice-status-text').textContent =
                `Listening in ${recognition.lang}…`;
        } catch (e) {
            console.error('start error', e);
        }
    }

    function stopListening() {
        if (recognition) {
            try { recognition.stop(); } catch (e) {}
            recognition = null;
        }
        els.micBtn.classList.remove('recording');
        setTimeout(() => { els.voiceStatus.classList.add('hidden'); }, 800);
    }

    els.micBtn.addEventListener('click', () => {
        if (els.micBtn.classList.contains('recording')) stopListening();
        else startListening();
    });
    if (els.voiceStopBtn) els.voiceStopBtn.addEventListener('click', stopListening);
}

(function bindIncidentTime() {
    const input = document.getElementById('incidentTimeInput');
    if (!input) return;
    function fmt(d) {
        const pad = n => String(n).padStart(2, '0');
        return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
    }
    function syncBounds() {
        const now = new Date();
        const fiveYrsAgo = new Date(now.getFullYear() - 5, now.getMonth(), now.getDate());
        input.max = fmt(now);
        input.min = fmt(fiveYrsAgo);
    }
    syncBounds();
    setInterval(syncBounds, 60_000);
    input.addEventListener('input', () => {
        const v = input.value;
        if (!v) return;
        const picked = new Date(v);
        if (picked > new Date()) {
            input.setCustomValidity('Incident time cannot be in the future.');
        } else {
            input.setCustomValidity('');
        }
    });
})();

(function bindHelpline() {
    const bar = document.getElementById('helplineBar');
    const close = document.getElementById('helplineClose');
    if (!bar || !close) return;
    if (sessionStorage.getItem('helpline_dismissed') === '1') bar.classList.add('hidden');
    close.addEventListener('click', () => {
        bar.classList.add('hidden');
        sessionStorage.setItem('helpline_dismissed', '1');
    });
})();

(function bindVictimAnon() {
    const anon = document.getElementById('victimAnon');
    const fields = document.getElementById('victimFields');
    if (!anon || !fields) return;
    function sync() { fields.style.display = anon.checked ? 'none' : 'grid'; }
    anon.addEventListener('change', sync);
    sync();
})();

let _locationsData = null;
async function loadLocations() {
    const stateSel = document.getElementById('locationState');
    const distSel = document.getElementById('locationDistrict');
    if (!stateSel) return;
    try {
        const r = await fetch(`${API_BASE}/locations`);
        const data = await r.json();
        if (!data.success) return;
        _locationsData = data.states;
        data.states.forEach(s => {
            const opt = document.createElement('option');
            opt.value = s.name; opt.textContent = s.name;
            stateSel.appendChild(opt);
        });
        stateSel.addEventListener('change', () => {
            distSel.innerHTML = '';
            const s = _locationsData.find(x => x.name === stateSel.value);
            if (!s) { distSel.disabled = true; distSel.innerHTML = '<option value="">— Select state first —</option>'; return; }
            distSel.disabled = false;
            distSel.innerHTML = '<option value="">— Select district —</option>';
            s.districts.forEach(d => {
                const o = document.createElement('option');
                o.value = d; o.textContent = d;
                distSel.appendChild(o);
            });
        });
    } catch (e) { console.error('Locations load failed:', e); }
}
loadLocations();

function gatherIntake() {
    const val = id => { const el = document.getElementById(id); return el ? el.value.trim() : ''; };
    const trackRadio = document.querySelector('input[name="track"]:checked');
    const track = trackRadio ? trackRadio.value : 'other';
    const anon = document.getElementById('victimAnon');
    const victim = (anon && anon.checked) ? null : {
        name: val('vName'), gender: val('vGender'), dob: val('vDob'),
        mobile: val('vMobile'), email: val('vEmail'),
        id_type: val('vIdType'), address: val('vAddress'),
    };
    const suspect = {
        name: val('sName'), phone: val('sPhone'), email: val('sEmail'),
        account_number: val('sAccount'), social_handle: val('sSocial'),
        ip_or_url: val('sIp'), address: val('sAddress'),
    };
    const hasSuspect = Object.values(suspect).some(v => v);
    const contactMobile = victim ? victim.mobile : '';
    return {
        women_child_track: track === 'women_child' ? 'true' : 'false',
        location_state: val('locationState'),
        location_district: val('locationDistrict'),
        location_police_station: val('locationPS'),
        loss_amount_inr: val('lossAmount'),
        victim_details: victim ? JSON.stringify(victim) : '',
        suspect_details: hasSuspect ? JSON.stringify(suspect) : '',
        contact_mobile: contactMobile,
    };
}

async function submitTxnDetails() {
    if (!lastCaseId) return;
    const val = id => { const el = document.getElementById(id); return el ? el.value.trim() : ''; };
    const hint = document.getElementById('txnHint');
    const btn = document.getElementById('submitTxnBtn');
    const amt = val('tAmount');
    if (!amt) { hint.textContent = 'Amount is required.'; hint.style.color = '#f87171'; return; }
    btn.disabled = true; hint.textContent = 'Submitting…'; hint.style.color = 'var(--text-muted)';
    try {
        const payload = {
            txn_id: val('tTxnId'), txn_date: val('tTxnDate'), amount_inr: amt,
            payment_method: val('tMethod'), payer_bank: val('tPayerBank'),
            payer_account: val('tPayerAcc'), payee_bank: val('tPayeeBank'),
            payee_account: val('tPayeeAcc'), payee_upi_id: val('tPayeeUpi'),
            merchant_or_recipient: val('tMerchant'), description: val('tDesc'),
        };
        const r = await fetch(`${API_BASE}/case/${encodeURIComponent(lastCaseId)}/transaction`, {
            method: 'POST', headers: {'Content-Type':'application/json'},
            body: JSON.stringify(payload),
        });
        const data = await r.json();
        if (!data.success) throw new Error(data.error || 'Failed');
        hint.textContent = 'Saved. Case marked complete and routed for triage.';
        hint.style.color = '#22c55e';
        document.getElementById('txnRequired').classList.add('hidden');
    } catch (e) {
        hint.textContent = e.message || 'Could not save.';
        hint.style.color = '#f87171';
        btn.disabled = false;
    }
}

let _awarenessCache = null;
async function getAwareness() {
    if (_awarenessCache) return _awarenessCache;
    try {
        const r = await fetch(`${API_BASE}/awareness`);
        const d = await r.json();
        if (d.success) _awarenessCache = d.content;
    } catch (e) { console.error('awareness fetch:', e); }
    return _awarenessCache;
}

async function renderAwarenessForCategory(category) {
    const slot = document.getElementById('awarenessForResult');
    if (!slot) return;
    const content = await getAwareness();
    if (!content) { slot.innerHTML = ''; return; }
    const cat = (content.categories || []).find(c => c.category === category);
    if (!cat) { slot.innerHTML = ''; return; }
    const ul = arr => arr.map(x => `<li>${escapeHtml(x)}</li>`).join('');
    slot.innerHTML = `
        <div class="result-section">
            <h4 class="result-section-title">${escapeHtml(cat.icon)} How to spot &amp; stop this next time</h4>
            <p class="section-hint">This is the attacker's playbook for ${escapeHtml(category)} — learn it once and you'll catch it instantly.</p>
            <div class="aw-card-body" style="padding:0;">
                <div class="aw-section aw-playbook">
                    <h5>How they operate</h5>
                    <ul>${ul(cat.attacker_playbook)}</ul>
                </div>
                <div class="aw-section aw-flags">
                    <h5>Red flags</h5>
                    <ul>${ul(cat.red_flags)}</ul>
                </div>
                <div class="aw-section aw-protect">
                    <h5>Protect yourself</h5>
                    <ul>${ul(cat.protect_yourself)}</ul>
                </div>
            </div>
            <p style="margin-top:12px;font-size:13px;color:var(--text-muted);">
                Full handbook: <a href="/awareness" style="color:var(--red-400);font-weight:600;">Cyber Awareness →</a>
            </p>
        </div>
    `;
}


(function bindTxnSubmit() {
    const btn = document.getElementById('submitTxnBtn');
    if (btn) btn.addEventListener('click', submitTxnDetails);
})();

setupVoice();

(function bindIncidentTime() {
    const input = document.getElementById('incidentTimeInput');
    if (!input) return;
    function fmt(d) {
        const pad = n => String(n).padStart(2, '0');
        return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
    }
    function syncBounds() {
        const now = new Date();
        const fiveYrsAgo = new Date(now.getFullYear() - 5, now.getMonth(), now.getDate());
        input.max = fmt(now);
        input.min = fmt(fiveYrsAgo);
    }
    syncBounds();
    setInterval(syncBounds, 60_000);
    input.addEventListener('input', () => {
        const v = input.value;
        if (!v) return;
        const picked = new Date(v);
        if (picked > new Date()) {
            input.setCustomValidity('Incident time cannot be in the future.');
        } else {
            input.setCustomValidity('');
        }
    });
})();

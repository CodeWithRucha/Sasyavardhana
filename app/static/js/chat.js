/* AI farm assistant page (templates/chatbot/chat.html).
   Sends multipart/form-data to POST /api/chat with fields:
     message  - text (optional)
     file     - image file (optional)
     language - value of the language select, e.g. "en-IN", "hi-IN"
   Expects {"response": "<markdown>"} or {"error": "..."} JSON back. */
(function () {
    'use strict';

    const API_URL = '/api/chat';

    const GREETINGS = {
        'en-IN': "Hello! I'm the Sasyavardhana farm assistant. Ask me about grape diseases, treatments, spray schedules or vineyard care, or attach a photo of a leaf and I'll help you work out what's wrong.",
        'hi-IN': 'नमस्ते! मैं सस्यवर्धन कृषि सहायक हूँ। अंगूर की बीमारियों, उपचार, छिड़काव या बाग की देखभाल के बारे में पूछें, या पत्ती की फोटो लगाएँ और मैं समस्या समझने में आपकी मदद करूँगा।',
        'mr-IN': 'नमस्कार! मी सस्यवर्धन कृषी सहाय्यक आहे. द्राक्षांचे रोग, उपचार, फवारणी किंवा बागेची निगा याबद्दल विचारा, किंवा पानाचा फोटो जोडा आणि मी समस्या ओळखायला मदत करेन.'
    };

    const els = {};
    let chatHistory = [];
    let recognition = null;
    let isRecording = false;
    let selectedFile = null;
    let previewUrl = null;
    let isWaiting = false;
    let hasUserMessage = false;
    let greetingRow = null;
    const synth = window.speechSynthesis || null;
    let activeSpeakButton = null;

    /* ---------- Helpers ---------- */
    function escapeHtml(str) {
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function inline(text) {
        // text is already HTML-escaped
        return text
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
            .replace(/__([^_]+)__/g, '<strong>$1</strong>')
            .replace(/(^|[^*])\*([^*\s][^*]*)\*(?!\*)/g, '$1<em>$2</em>');
    }

    // Tiny, safe markdown: escape first, then headings, lists, bold/italic, line breaks.
    function renderMarkdown(src) {
        const lines = escapeHtml(src).replace(/\r\n?/g, '\n').split('\n');
        let html = '';
        let listType = null;
        let para = [];

        const flushPara = () => {
            if (para.length) { html += '<p>' + para.map(inline).join('<br>') + '</p>'; para = []; }
        };
        const closeList = () => {
            if (listType) { html += '</' + listType + '>'; listType = null; }
        };

        lines.forEach((raw) => {
            const line = raw.trim();
            let m;
            if (!line) { flushPara(); closeList(); return; }
            if ((m = line.match(/^#{1,6}\s+(.*)$/))) {
                flushPara(); closeList();
                html += '<h4>' + inline(m[1]) + '</h4>';
            } else if ((m = line.match(/^[-*\u2022]\s+(.*)$/))) {
                flushPara();
                if (listType !== 'ul') { closeList(); html += '<ul>'; listType = 'ul'; }
                html += '<li>' + inline(m[1]) + '</li>';
            } else if ((m = line.match(/^\d+[.)]\s+(.*)$/))) {
                flushPara();
                if (listType !== 'ol') { closeList(); html += '<ol>'; listType = 'ol'; }
                html += '<li>' + inline(m[1]) + '</li>';
            } else {
                closeList();
                para.push(line);
            }
        });
        flushPara();
        closeList();
        return html;
    }

    function plainText(markdown) {
        return String(markdown).replace(/[*_`#>]/g, '').replace(/^\s*[-\u2022]\s+/gm, '');
    }

    function timeNow() {
        return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    function scrollToBottom() {
        els.messages.scrollTop = els.messages.scrollHeight;
    }

    function language() {
        return els.language.value;
    }

    /* ---------- Messages ---------- */
    function addMessage(text, isBot, opts) {
        opts = opts || {};
        const row = document.createElement('div');
        row.className = 'chat-row ' + (isBot ? 'is-bot' : 'is-user') + (opts.error ? ' is-error' : '');

        if (isBot) {
            const avatar = document.createElement('span');
            avatar.className = 'chat-avatar is-small';
            avatar.innerHTML = opts.error ? '<i class="fas fa-triangle-exclamation"></i>' : '<i class="fas fa-robot"></i>';
            row.appendChild(avatar);
        }

        const wrap = document.createElement('div');
        const bubble = document.createElement('div');
        bubble.className = 'chat-bubble';

        if (opts.imageUrl) {
            const img = document.createElement('img');
            img.className = 'chat-bubble-img';
            img.src = opts.imageUrl;
            img.alt = 'Attached photo';
            bubble.appendChild(img);
        }

        if (isBot) {
            const body = document.createElement('div');
            body.innerHTML = renderMarkdown(text);
            bubble.appendChild(body);
        } else if (text) {
            bubble.appendChild(document.createTextNode(text));
        }

        const meta = document.createElement('div');
        meta.className = 'chat-meta';
        const time = document.createElement('span');
        time.textContent = timeNow();
        meta.appendChild(time);

        if (isBot && synth && !opts.error) {
            const speakButton = document.createElement('button');
            speakButton.type = 'button';
            speakButton.className = 'speak-btn';
            speakButton.title = 'Read aloud';
            speakButton.setAttribute('aria-label', 'Read this reply aloud');
            speakButton.innerHTML = '<i class="fas fa-volume-high"></i>';
            speakButton.addEventListener('click', () => toggleSpeech(text, speakButton));
            meta.appendChild(speakButton);
            if (opts.autoSpeak && els.autoSpeak.checked) speakText(text, speakButton);
        }

        wrap.appendChild(bubble);
        wrap.appendChild(meta);
        row.appendChild(wrap);
        els.messages.appendChild(row);
        scrollToBottom();

        if (!isBot) addToHistory(text || 'Photo diagnosis');
        return row;
    }

    function addWelcomeMessage() {
        const text = GREETINGS[language()] || GREETINGS['en-IN'];
        greetingRow = addMessage(text, true);
    }

    function showTyping() {
        const row = document.createElement('div');
        row.className = 'chat-row is-bot';
        row.id = 'typingIndicator';
        row.innerHTML = '<span class="chat-avatar is-small"><i class="fas fa-robot"></i></span>' +
            '<div class="chat-bubble chat-typing" aria-label="Assistant is typing"><span></span><span></span><span></span></div>';
        els.messages.appendChild(row);
        scrollToBottom();
    }

    function hideTyping() {
        const row = document.getElementById('typingIndicator');
        if (row) row.remove();
    }

    function setWaiting(waiting) {
        isWaiting = waiting;
        els.send.disabled = waiting;
        els.send.innerHTML = waiting
            ? '<span class="spinner-border spinner-border-sm" aria-hidden="true"></span>'
            : '<i class="fas fa-paper-plane"></i>';
    }

    /* ---------- Sending ---------- */
    async function sendMessage() {
        if (isWaiting) return;
        const text = els.input.value.trim();
        if (!text && !selectedFile) return;

        stopRecording();
        hasUserMessage = true;
        addMessage(text, false, { imageUrl: selectedFile ? previewUrl : null });

        const formData = new FormData();
        if (text) formData.append('message', text);
        if (selectedFile) formData.append('file', selectedFile);
        formData.append('language', language());

        els.input.value = '';
        autoGrow();
        // Keep the object URL alive for the bubble image; just detach it from the composer.
        clearAttachment(false);

        setWaiting(true);
        showTyping();
        try {
            const response = await fetch(API_URL, { method: 'POST', body: formData });
            let data = null;
            try { data = await response.json(); } catch (e) { data = null; }

            hideTyping();
            if (response.ok && data && data.response) {
                addMessage(data.response, true, { autoSpeak: true });
            } else {
                const reason = (data && (data.error || data.message)) ||
                    ('The server returned an error (' + response.status + ').');
                addMessage('**Sorry, I could not answer that.**\n' + reason + '\nPlease try again in a moment.', true, { error: true });
            }
        } catch (error) {
            console.error('Error sending message:', error);
            hideTyping();
            addMessage('**Connection problem.**\nI could not reach the server. Check your internet connection and try again.', true, { error: true });
        } finally {
            setWaiting(false);
            els.input.focus();
        }
    }

    /* ---------- Image attachment ---------- */
    function setupFileUpload() {
        els.uploadBtn.addEventListener('click', () => els.fileUpload.click());
        els.fileUpload.addEventListener('change', (e) => {
            const file = e.target.files && e.target.files[0];
            if (!file) return;
            if (!file.type.startsWith('image/')) {
                addMessage('Please attach an image file (JPG or PNG).', true, { error: true });
                els.fileUpload.value = '';
                return;
            }
            selectedFile = file;
            if (previewUrl) URL.revokeObjectURL(previewUrl);
            previewUrl = URL.createObjectURL(file);
            els.imagePreview.src = previewUrl;
            els.fileName.textContent = file.name;
            els.fileInfo.classList.remove('d-none');
        });
        els.removeFileBtn.addEventListener('click', () => clearAttachment(true));
    }

    function clearAttachment(revoke) {
        if (revoke && previewUrl) URL.revokeObjectURL(previewUrl);
        previewUrl = null;
        selectedFile = null;
        els.fileUpload.value = '';
        els.imagePreview.removeAttribute('src');
        els.fileInfo.classList.add('d-none');
    }

    /* ---------- Voice input ---------- */
    function setupVoiceRecognition() {
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) {
            els.voiceBtn.classList.add('d-none');
            return;
        }
        recognition = new SR();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = language();

        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            els.input.value = els.input.value ? els.input.value + ' ' + transcript : transcript;
            autoGrow();
            stopRecording();
        };
        recognition.onerror = (event) => {
            console.error('Speech recognition error:', event.error);
            stopRecording();
            if (event.error !== 'aborted' && event.error !== 'no-speech') {
                addMessage("Sorry, I couldn't hear that clearly. Please try again or type your question.", true, { error: true });
            }
        };
        recognition.onend = stopRecording;
        els.voiceBtn.addEventListener('click', toggleRecording);
    }

    function toggleRecording() {
        if (isRecording) { stopRecording(); return; }
        try {
            recognition.lang = language();
            recognition.start();
            isRecording = true;
            els.voiceBtn.classList.add('recording');
            els.voiceBtn.setAttribute('aria-pressed', 'true');
            els.recording.classList.remove('d-none');
            els.hint.classList.add('d-none');
        } catch (error) {
            console.error('Error starting speech recognition:', error);
        }
    }

    function stopRecording() {
        if (!isRecording) return;
        isRecording = false;
        try { recognition.stop(); } catch (e) { /* already stopped */ }
        els.voiceBtn.classList.remove('recording');
        els.voiceBtn.setAttribute('aria-pressed', 'false');
        els.recording.classList.add('d-none');
        els.hint.classList.remove('d-none');
    }

    /* ---------- Text to speech ---------- */
    function stopSpeaking() {
        if (synth) synth.cancel();
        if (activeSpeakButton) activeSpeakButton.classList.remove('speaking');
        activeSpeakButton = null;
    }

    function toggleSpeech(text, button) {
        if (activeSpeakButton === button) { stopSpeaking(); return; }
        speakText(text, button);
    }

    function speakText(text, button) {
        if (!synth) return;
        stopSpeaking();
        const lang = language();
        const sentences = plainText(text).split(/(?<=[\u0964.!?])\s+|\n+/).filter((s) => s.trim());
        if (!sentences.length) return;

        activeSpeakButton = button || null;
        if (button) button.classList.add('speaking');

        sentences.forEach((sentence, index) => {
            const utterance = new SpeechSynthesisUtterance(sentence.trim());
            utterance.lang = lang;
            utterance.rate = 0.9;
            utterance.pitch = 1;
            setVoiceForLanguage(utterance, lang);
            if (index === sentences.length - 1) {
                utterance.onend = () => {
                    if (activeSpeakButton === button && button) button.classList.remove('speaking');
                    if (activeSpeakButton === button) activeSpeakButton = null;
                };
            }
            synth.speak(utterance);
        });
    }

    function setVoiceForLanguage(utterance, languageCode) {
        const voices = synth.getVoices();
        const base = languageCode.split('-')[0];
        const voice = voices.find((v) => v.lang === languageCode) ||
            voices.find((v) => v.lang.startsWith(base)) ||
            (base !== 'en' && voices.find((v) => v.lang.includes('IN')));
        if (voice) utterance.voice = voice;
    }

    /* ---------- History ---------- */
    function addToHistory(text) {
        chatHistory.unshift({ text: text, timestamp: timeNow() });
        updateHistoryDisplay();
    }

    function updateHistoryDisplay() {
        els.historyList.innerHTML = '';
        els.historyEmpty.classList.toggle('d-none', chatHistory.length > 0);
        chatHistory.forEach((item) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'history-item';
            btn.title = item.text;
            const small = document.createElement('small');
            small.textContent = item.timestamp;
            const span = document.createElement('span');
            span.textContent = item.text;
            btn.appendChild(small);
            btn.appendChild(span);
            btn.addEventListener('click', () => fillInput(item.text));
            els.historyList.appendChild(btn);
        });
    }

    /* ---------- Composer ---------- */
    function autoGrow() {
        els.input.style.height = 'auto';
        els.input.style.height = Math.min(els.input.scrollHeight, 160) + 'px';
    }

    function fillInput(text) {
        els.input.value = text;
        autoGrow();
        els.input.focus();
    }

    function resetChat() {
        stopSpeaking();
        stopRecording();
        els.messages.innerHTML = '';
        hasUserMessage = false;
        addWelcomeMessage();
    }

    function init() {
        els.messages = document.getElementById('messagesContainer');
        els.input = document.getElementById('userInput');
        els.send = document.getElementById('sendBtn');
        els.uploadBtn = document.getElementById('uploadBtn');
        els.fileUpload = document.getElementById('fileUpload');
        els.fileInfo = document.getElementById('fileInfoContainer');
        els.fileName = document.getElementById('fileName');
        els.imagePreview = document.getElementById('imagePreview');
        els.removeFileBtn = document.getElementById('removeFileBtn');
        els.voiceBtn = document.getElementById('voiceBtn');
        els.recording = document.getElementById('recordingIndicator');
        els.hint = document.getElementById('composerHint');
        els.language = document.getElementById('languageSelector');
        els.autoSpeak = document.getElementById('autoSpeakToggle');
        els.historyList = document.getElementById('historyList');
        els.historyEmpty = document.getElementById('historyEmpty');
        if (!els.messages) return;

        setupFileUpload();
        setupVoiceRecognition();

        els.send.addEventListener('click', sendMessage);
        els.input.addEventListener('input', autoGrow);
        els.input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
                e.preventDefault();
                sendMessage();
            }
        });

        document.querySelectorAll('#suggestionChips .chat-chip').forEach((chip) => {
            chip.addEventListener('click', () => fillInput(chip.textContent.trim()));
        });

        els.language.addEventListener('change', () => {
            if (recognition) recognition.lang = language();
            stopSpeaking();
            // Re-greet in the new language until the farmer has asked something.
            if (!hasUserMessage && greetingRow) {
                greetingRow.remove();
                addWelcomeMessage();
            }
        });

        document.getElementById('clearChatBtn').addEventListener('click', resetChat);

        if (synth) synth.onvoiceschanged = () => synth.getVoices();

        updateHistoryDisplay();
        addWelcomeMessage();
    }

    document.addEventListener('DOMContentLoaded', init);
})();

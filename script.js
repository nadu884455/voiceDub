const API_BASE = window.location.origin;

// Tab Navigation
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab).classList.add('active');
    });
});

// File Upload Handler
const videoInput = document.getElementById('videoInput');
const fileName = document.getElementById('fileName');
const processBtn = document.getElementById('processBtn');

videoInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileName.textContent = '✅ ' + file.name;
        processBtn.disabled = false;
    }
});

// Process Upload Button
processBtn.addEventListener('click', async () => {
    const file = videoInput.files[0];
    const lang = document.getElementById('langSelect').value;
    const statusList = document.getElementById('statusList');
    const downloadArea = document.getElementById('downloadArea');
    
    statusList.innerHTML = '<div class="status-item active"><span class="status-icon">⏳</span> Processing...</div>';
    downloadArea.innerHTML = '';
    
    try {
        const formData = new FormData();
        formData.append('video', file);
        
        // Transcribe
        statusList.innerHTML = '<div class="status-item active"><span class="status-icon">🎤</span> Transcribing...</div>';
        const transcribeRes = await fetch(API_BASE + '/transcribe', {
            method: 'POST',
            body: formData
        });
        const transcribeData = await transcribeRes.json();
        
        if (transcribeData.error) throw new Error(transcribeData.error);
        
        // Translate
        statusList.innerHTML = '<div class="status-item active"><span class="status-icon">🌐</span> Translating...</div>';
        const translateRes = await fetch(API_BASE + '/translate', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({text: transcribeData.full_text, target_lang: lang.split('-')[0]})
        });
        const translateData = await translateRes.json();
        
        if (translateData.error) throw new Error(translateData.error);
        
        // TTS
        statusList.innerHTML = '<div class="status-item active"><span class="status-icon">🔊</span> Generating voice...</div>';
        const ttsRes = await fetch(API_BASE + '/tts', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({text: translateData.translated_text, language: lang})
        });
        
        if (!ttsRes.ok) throw new Error('TTS failed');
        const audioBlob = await ttsRes.blob();
        
        // Merge
        statusList.innerHTML = '<div class="status-item active"><span class="status-icon">🎬</span> Merging video...</div>';
        const mergeForm = new FormData();
        mergeForm.append('video', file);
        mergeForm.append('audio', audioBlob);
        
        const mergeRes = await fetch(API_BASE + '/merge', {
            method: 'POST',
            body: mergeForm
        });
        
        if (!mergeRes.ok) throw new Error('Merge failed');
        const videoBlob = await mergeRes.blob();
        
        statusList.innerHTML = '<div class="status-item done"><span class="status-icon">✅</span> Complete!</div>';
        
        const url = URL.createObjectURL(videoBlob);
        downloadArea.innerHTML = '<a href="' + url + '" download="dubbed_video.mp4" class="download-btn">⬇️ Download Dubbed Video</a>';
        
    } catch (err) {
        statusList.innerHTML = '<div class="status-item" style="color:#ef4444"><span class="status-icon">❌</span> ' + err.message + '</div>';
    }
});

// Movie Search
document.getElementById('movieSearchBtn').addEventListener('click', async () => {
    const query = document.getElementById('movieSearch').value;
    const resultsDiv = document.getElementById('movieResults');
    
    if (!query) return;
    
    resultsDiv.innerHTML = '<p style="text-align:center;color:var(--text-muted)">Searching...</p>';
    
    try {
        const res = await fetch(API_BASE + '/search-movies?q=' + encodeURIComponent(query));
        const data = await res.json();
        
        let html = '<h3 style="margin:20px 0 10px;color:var(--primary-glow)">📽️ Direct Downloads:</h3>';
        
        if (data.results && data.results.length > 0) {
            data.results.forEach(movie => {
                html += '<div class="result-link-card">' +
                    '<div class="rl-header"><span class="rl-icon">🎬</span><strong>' + movie.title + '</strong></div>' +
                    '<p class="rl-desc">Year: ' + movie.year + ' | Source: ' + movie.source + '</p>' +
                    '<a href="' + movie.download_url + '" target="_blank" class="rl-btn">Watch Now</a>' +
                    '</div>';
            });
        } else {
            html += '<p style="color:var(--text-muted)">No direct downloads found. Try streaming platforms below:</p>';
        }
        
        html += '<h3 style="margin:30px 0 10px;color:var(--accent-glow)">🌐 Streaming Platforms:</h3>';
        
        data.streaming_links.forEach(link => {
            html += '<div class="result-link-card">' +
                '<div class="rl-header"><span class="rl-icon">' + link.icon + '</span><strong>' + link.name + '</strong></div>' +
                '<p class="rl-desc">' + link.description + '</p>' +
                '<a href="' + link.url + '" target="_blank" class="rl-btn">Open Platform</a>' +
                '</div>';
        });
        
        resultsDiv.innerHTML = html;
        
    } catch (err) {
        resultsDiv.innerHTML = '<p style="color:#ef4444">Error: ' + err.message + '</p>';
    }
});

// Drama Search
document.getElementById('dramaSearchBtn').addEventListener('click', async () => {
    const query = document.getElementById('dramaSearch').value;
    const resultsDiv = document.getElementById('dramaResults');
    
    if (!query) return;
    
    resultsDiv.innerHTML = '<p style="text-align:center;color:var(--text-muted)">Searching...</p>';
    
    try {
        const res = await fetch(API_BASE + '/search-dramas?q=' + encodeURIComponent(query));
        const data = await res.json();
        
        let html = '<h3 style="margin:20px 0 10px;color:var(--primary-glow)">📀 Available Downloads:</h3>';
        
        if (data.results && data.results.length > 0) {
            data.results.forEach(drama => {
                html += '<div class="result-link-card">' +
                    '<div class="rl-header"><span class="rl-icon">📺</span><strong>' + drama.title + '</strong></div>' +
                    '<p class="rl-desc">Year: ' + drama.year + ' | Source: ' + drama.source + '</p>' +
                    '<a href="' + drama.download_url + '" target="_blank" class="rl-btn">Watch Now</a>' +
                    '</div>';
            });
        } else {
            html += '<p style="color:var(--text-muted)">Browse these platforms for Asian dramas:</p>';
        }
        
        html += '<h3 style="margin:30px 0 10px;color:var(--accent-glow)">🌏 Asian Drama Platforms:</h3>';
        
        data.streaming_links.forEach(link => {
            const regionBadge = link.region ? '<span style="background:var(--primary);padding:2px 8px;border-radius:6px;font-size:11px;margin-left:8px">' + link.region + '</span>' : '';
            html += '<div class="result-link-card">' +
                '<div class="rl-header"><span class="rl-icon">' + link.icon + '</span><strong>' + link.name + '</strong>' + regionBadge + '</div>' +
                '<p class="rl-desc">' + link.description + '</p>' +
                '<a href="' + link.url + '" target="_blank" class="rl-btn">Open Platform</a>' +
                '</div>';
        });
        
        resultsDiv.innerHTML = html;
        
    } catch (err) {
        resultsDiv.innerHTML = '<p style="color:#ef4444">Error: ' + err.message + '</p>';
    }
});

// Live TV Search
document.getElementById('liveSearchBtn').addEventListener('click', async () => {
    const query = document.getElementById('liveSearch').value;
    const resultsDiv = document.getElementById('liveResults');
    
    if (!query) return;
    
    resultsDiv.innerHTML = '<p style="text-align:center;color:var(--text-muted)">Searching...</p>';
    
    try {
        const res = await fetch(API_BASE + '/search-livestream?q=' + encodeURIComponent(query));
        const data = await res.json();
        
        let html = '<h3 style="margin:20px 0 10px;color:var(--primary-glow)">📡 Live TV Options:</h3>';
        
        data.livestream_links.forEach(link => {
            html += '<div class="result-link-card">' +
                '<div class="rl-header"><span class="rl-icon">' + link.icon + '</span><strong>' + link.name + '</strong></div>' +
                '<p class="rl-desc">' + link.description + '</p>' +
                '<a href="' + link.url + '" target="_blank" class="rl-btn">Open Platform</a>' +
                '</div>';
        });
        
        resultsDiv.innerHTML = html;
        
    } catch (err) {
        resultsDiv.innerHTML = '<p style="color:#ef4444">Error: ' + err.message + '</p>';
    }
});

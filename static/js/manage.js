(function () {
    const sourcesList = document.getElementById('sources-list');
    const typeSelect = document.getElementById('add-type');
    const configGroup = document.getElementById('config-group');

    typeSelect.addEventListener('change', () => {
        configGroup.style.display = typeSelect.value === 'rss' ? 'none' : 'block';
    });

    async function loadSources() {
        const resp = await fetch('/api/sources');
        const data = await resp.json();
        sourcesList.innerHTML = '';
        for (const source of data.sources) {
            sourcesList.appendChild(renderSourceCard(source));
        }
        if (data.sources.length === 0) {
            sourcesList.innerHTML = '<div class="empty-state"><p>ソースがまだありません。上のフォームから追加してください。</p></div>';
        }
    }

    function renderSourceCard(source) {
        const div = document.createElement('div');
        div.className = 'source-card';
        div.dataset.id = source.id;
        div.innerHTML = `
            <div class="source-card-header">
                <h3>${escapeHtml(source.name)}</h3>
                <label class="toggle">
                    <input type="checkbox" ${source.enabled ? 'checked' : ''}
                           onchange="toggleEnabled(${source.id}, this.checked)">
                    <span class="toggle-slider"></span>
                </label>
            </div>
            <div class="source-card-meta">
                <span>${source.type.toUpperCase()}</span> &middot;
                <span>${escapeHtml(source.url)}</span>
            </div>
            <div class="source-card-actions">
                <button class="btn btn-outline" onclick="testSource(${source.id}, this)">テスト</button>
                <button class="btn btn-danger" onclick="deleteSource(${source.id}, '${escapeHtml(source.name)}')">削除</button>
            </div>
            <div class="test-results" id="test-${source.id}" style="display:none"></div>
        `;
        return div;
    }

    window.addSource = async function () {
        const name = document.getElementById('add-name').value.trim();
        const type = document.getElementById('add-type').value;
        const url = document.getElementById('add-url').value.trim();
        const configText = document.getElementById('add-config').value.trim();

        if (!name || !url) {
            showToast('名前とURLは必須です');
            return;
        }

        let config_json = '{}';
        if (type !== 'rss' && configText) {
            try {
                JSON.parse(configText);
                config_json = configText;
            } catch (e) {
                showToast('設定のJSONが不正です');
                return;
            }
        }

        try {
            await fetch('/api/sources', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, type, url, config_json }),
            });
            document.getElementById('add-name').value = '';
            document.getElementById('add-url').value = '';
            document.getElementById('add-config').value = '{}';
            showToast('ソースを追加しました');
            loadSources();
        } catch (e) {
            showToast('ソースの追加に失敗しました');
        }
    };

    window.toggleEnabled = async function (id, enabled) {
        const card = document.querySelector(`.source-card[data-id="${id}"]`);
        const source = await (await fetch(`/api/sources`)).json();
        const s = source.sources.find(s => s.id === id);
        if (!s) return;

        await fetch(`/api/sources/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name: s.name,
                type: s.type,
                url: s.url,
                config_json: s.config_json,
                enabled: enabled ? 1 : 0,
            }),
        });
        showToast(enabled ? '有効にしました' : '無効にしました');
    };

    window.testSource = async function (id, btn) {
        const resultsDiv = document.getElementById('test-' + id);
        btn.textContent = 'テスト中...';
        btn.disabled = true;

        try {
            const resp = await fetch(`/api/sources/${id}/test`, { method: 'POST' });
            const data = await resp.json();

            if (data.error) {
                resultsDiv.innerHTML = `<p style="color:var(--danger)">${escapeHtml(data.error)}</p>`;
            } else {
                resultsDiv.innerHTML = data.articles.map(a => `
                    <div class="test-article">
                        <strong>${escapeHtml(a.title)}</strong><br>
                        <span style="color:var(--text-secondary)">${escapeHtml(a.content)}</span>
                    </div>
                `).join('');
            }
            resultsDiv.style.display = 'block';
        } catch (e) {
            resultsDiv.innerHTML = '<p style="color:var(--danger)">テストに失敗しました</p>';
            resultsDiv.style.display = 'block';
        }

        btn.textContent = 'テスト';
        btn.disabled = false;
    };

    window.deleteSource = async function (id, name) {
        if (!confirm(`「${name}」を削除しますか？関連する記事もすべて削除されます。`)) return;
        await fetch(`/api/sources/${id}`, { method: 'DELETE' });
        showToast('削除しました');
        loadSources();
    };

    function escapeHtml(str) {
        if (!str) return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    function showToast(msg) {
        const toast = document.getElementById('toast');
        toast.textContent = msg;
        toast.classList.add('show');
        setTimeout(() => toast.classList.remove('show'), 2500);
    }

    loadSources();
})();

(function () {
    const state = {
        offset: 0,
        limit: 30,
        loading: false,
        hasMore: true,
        filter: 'all',
        sourceId: null,
        mode: 'top',
    };

    const feed = document.getElementById('feed');
    const sentinel = document.getElementById('sentinel');
    const sourceSelect = document.getElementById('source-select');

    // --- Load articles ---
    async function loadArticles() {
        if (state.loading || !state.hasMore) return;
        state.loading = true;
        sentinel.style.display = 'block';

        const params = new URLSearchParams({
            offset: state.offset,
            limit: state.limit,
            mode: state.mode,
        });
        if (state.sourceId) params.set('source_id', state.sourceId);
        if (state.filter === 'read') params.set('read_only', '1');
        if (state.filter === 'bookmarked') params.set('bookmarked_only', '1');

        try {
            const resp = await fetch('/api/articles?' + params);
            const data = await resp.json();
            state.hasMore = data.has_more;
            state.offset += data.articles.length;

            if (data.articles.length === 0 && state.offset === 0) {
                const msg = state.mode === 'top'
                    ? '<p>新着記事はありません。</p><p>すべてチェック済みです。</p>'
                    : '<p>記事がありません。</p>';
                feed.innerHTML = '<div class="empty-state">' + msg + '</div>';
            }

            const idsToMark = [];
            for (const article of data.articles) {
                feed.appendChild(renderCard(article));
                if (state.mode === 'top' && !article.is_read) {
                    idsToMark.push(article.id);
                }
            }

            // Auto-mark as read in top mode
            if (idsToMark.length > 0) {
                fetch('/api/articles/mark-read', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ids: idsToMark }),
                }).then(() => updateCounts());
            }
        } catch (e) {
            console.error('Failed to load articles:', e);
        }

        state.loading = false;
        if (!state.hasMore) sentinel.style.display = 'none';
    }

    // --- Render card ---
    function renderCard(article) {
        const card = document.createElement('article');
        card.className = 'card';
        card.dataset.id = article.id;

        let imageHtml = '';
        if (article.image_url) {
            imageHtml = `<img class="card-image" src="${escapeHtml(article.image_url)}" loading="lazy" alt="" onerror="this.style.display='none'">`;
        }

        let summaryHtml = '';
        if (article.summary) {
            const lines = article.summary.split('\n').filter(l => l.trim());
            summaryHtml = '<div class="card-summary">' +
                lines.map(l => `<p>${escapeHtml(l)}</p>`).join('') +
                '</div>';
        }

        const rankBadge = renderRankBadge(article.engagement_rank, article.engagement_score);

        card.innerHTML = `
            <div class="card-header">
                <span class="source-name">${escapeHtml(article.source_name || '')}</span>
                ${rankBadge}
                <span class="sep">&middot;</span>
                <span class="time-ago">${timeAgo(article.published_at)}</span>
            </div>
            <h3 class="card-title">
                <a href="${escapeHtml(article.url)}" target="_blank" rel="noopener">${escapeHtml(article.title_ja || article.title)}</a>
            </h3>
            ${summaryHtml}
            ${imageHtml}
            <div class="card-actions">
                <button class="btn-bookmark ${article.is_bookmarked ? 'bookmarked' : ''}"
                        onclick="event.stopPropagation(); toggleBookmark(${article.id}, this)"
                        title="ブックマーク">
                    ${article.is_bookmarked ? '&#9733;' : '&#9734;'}
                </button>
            </div>
        `;

        card.addEventListener('click', (e) => {
            if (e.target.tagName === 'A' || e.target.tagName === 'BUTTON') return;
            const link = card.querySelector('.card-title a');
            if (link) {
                window.open(link.href, '_blank');
            }
        });

        return card;
    }

    // --- Actions ---
    window.toggleBookmark = async function (id, btn) {
        const isBookmarked = btn.classList.contains('bookmarked');
        const newState = isBookmarked ? 0 : 1;
        btn.classList.toggle('bookmarked');
        btn.innerHTML = newState ? '&#9733;' : '&#9734;';
        await fetch(`/api/articles/${id}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ is_bookmarked: newState }),
        });
    };

    window.collectNow = async function () {
        const btn = document.querySelector('.btn-collect');
        btn.classList.add('collecting');
        btn.innerHTML = '&#x21bb;';
        try {
            const resp = await fetch('/api/collect', { method: 'POST' });
            const data = await resp.json();
            showToast(`${data.total}件の記事を収集しました`);
            resetFeed();
        } catch (e) {
            showToast('収集に失敗しました');
        }
        btn.classList.remove('collecting');
    };

    // --- Filters ---
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.filter = btn.dataset.filter;
            state.mode = btn.dataset.mode || 'all';
            resetFeed();
        });
    });

    sourceSelect.addEventListener('change', () => {
        state.sourceId = sourceSelect.value || null;
        resetFeed();
    });

    function resetFeed() {
        state.offset = 0;
        state.hasMore = true;
        feed.innerHTML = '';
        loadArticles();
    }

    // --- Load sources for filter ---
    async function loadSources() {
        try {
            const resp = await fetch('/api/sources');
            const data = await resp.json();
            for (const source of data.sources) {
                const opt = document.createElement('option');
                opt.value = source.id;
                const count = source.article_count || 0;
                opt.textContent = count > 0 ? `${source.name} (${count})` : source.name;
                sourceSelect.appendChild(opt);
            }
        } catch (e) {
            console.error('Failed to load sources:', e);
        }
    }

    // --- Infinite scroll ---
    const observer = new IntersectionObserver(entries => {
        if (entries[0].isIntersecting && !state.loading && state.hasMore) {
            loadArticles();
        }
    }, { rootMargin: '200px' });
    observer.observe(sentinel);

    // --- Helpers ---
    function renderRankBadge(rank, score) {
        if (score && score > 0) {
            let cls;
            if (score >= 81) cls = 'score-hot';
            else if (score >= 61) cls = 'score-high';
            else if (score >= 41) cls = 'score-mid';
            else cls = 'score-low';
            return '<span class="score-badge ' + cls + '" title="重要度 ' + score + '/100">' + score + '</span>';
        }
        return '';
    }

    function timeAgo(dateStr) {
        if (!dateStr) return '';
        const date = new Date(dateStr);
        const now = new Date();
        const seconds = Math.floor((now - date) / 1000);

        if (seconds < 60) return '今';
        const minutes = Math.floor(seconds / 60);
        if (minutes < 60) return minutes + '分前';
        const hours = Math.floor(minutes / 60);
        if (hours < 24) return hours + '時間前';
        const days = Math.floor(hours / 24);
        if (days < 30) return days + '日前';
        return date.toLocaleDateString('ja-JP', { month: 'short', day: 'numeric' });
    }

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

    // --- Counts ---
    async function updateCounts() {
        try {
            const [unread, read] = await Promise.all([
                fetch('/api/articles/unread-count').then(r => r.json()),
                fetch('/api/articles/read-count').then(r => r.json()),
            ]);
            const btnNew = document.querySelector('.filter-btn[data-mode="top"]');
            if (btnNew) {
                btnNew.textContent = unread.count > 0 ? `新着 (${unread.count})` : '新着';
            }
            const btnArchive = document.querySelector('.filter-btn[data-filter="read"]');
            if (btnArchive) {
                btnArchive.textContent = read.count > 0 ? `アーカイブ (${read.count})` : 'アーカイブ';
            }
        } catch (e) {}
    }

    // --- Init ---
    loadSources();
    updateCounts();
    loadArticles();
})();

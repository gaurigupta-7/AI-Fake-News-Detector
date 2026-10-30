/**
 * FactGuard UI Module
 * Handles visual rendering, animations, notifications, and DOM updates.
 */

const $ = (id) => document.getElementById(id);

const FactGuardUI = {
    showToast(message, type = 'info') {
        const existing = document.querySelector('.app-toast');
        if (existing) existing.remove();

        const toast = document.createElement('div');
        toast.className =
            'app-toast toast fixed bottom-6 right-6 z-[100] max-w-sm glass-panel rounded-xl px-4 py-3 shadow-2xl flex items-center gap-3';

        const icon =
            type === 'success' ? 'check_circle' : type === 'error' ? 'error' : 'info';
        const iconClass =
            type === 'success'
                ? 'text-success'
                : type === 'error'
                ? 'text-error'
                : 'text-primary';

        toast.innerHTML = `
            <span class="material-symbols-outlined ${iconClass}">${icon}</span>
            <span class="text-sm">${this.escapeHTML(message)}</span>
        `;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 3200);
    },

    escapeHTML(value) {
        return String(value).replace(/[&<>"']/g, (char) => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;',
        }[char]));
    },

    closeMenus() {
        $('notification-panel')?.classList.add('hidden');
        $('profile-menu')?.classList.add('hidden');
    },

    verdictColor(verdict) {
        const map = {
            REAL: 'text-success',
            FAKE: 'text-error',
            UNVERIFIED: 'text-amber-400',
            MISLEADING: 'text-amber-400',
        };
        return map[String(verdict).toUpperCase()] || 'text-on-surface-variant';
    },

    renderResults(data) {
        const results = $('results-area');
        if (!results) return;

        results.classList.remove('hidden');
        requestAnimationFrame(() => results.classList.remove('opacity-0', 'translate-y-10'));
        results.scrollIntoView({ behavior: 'smooth', block: 'start' });

        const finalScore = Math.max(0, Math.min(100, Number(data.score) || 0));
        const circle = $('score-circle');
        const scoreDisplay = $('score-text');
        const circumference = 2 * Math.PI * 92;
        const offset = circumference - (finalScore / 100) * circumference;

        if (circle) {
            circle.style.strokeDashoffset = offset;
        }

        let currentScore = 0;
        clearInterval(window.__scoreInterval);
        if (scoreDisplay) {
            window.__scoreInterval = setInterval(() => {
                currentScore = Math.min(finalScore, currentScore + 1);
                scoreDisplay.innerText = Math.round(currentScore);
                if (currentScore >= finalScore) clearInterval(window.__scoreInterval);
            }, 18);
        }

        const verdict = String(data.verdict || 'UNVERIFIED').toUpperCase();
        const badge = $('verdict-badge');
        if (badge) {
            badge.innerText = verdict;
            badge.classList.remove(
                'bg-error',
                'text-black',
                'bg-success',
                'bg-amber-400',
                'bg-surface-container-high',
                'badge-real',
                'badge-fake',
                'badge-misleading',
                'badge-unverified'
            );

            const circleColors = {
                REAL: '#22c55e',
                FAKE: '#ff4d4d',
                MISLEADING: '#f59e0b',
                UNVERIFIED: '#6b7280',
            };
            if (circle) circle.style.stroke = circleColors[verdict] || '#6b7280';

            if (verdict === 'REAL') badge.classList.add('badge-real');
            else if (verdict === 'MISLEADING') badge.classList.add('badge-misleading');
            else if (verdict === 'FAKE') badge.classList.add('badge-fake');
            else badge.classList.add('badge-unverified');
        }

        const summaryEl = $('summary-text');
        if (summaryEl) {
            summaryEl.innerText = data.summary || 'No summary was returned.';
        }

        // Render Explainable AI (LIME) token analysis
        this.renderXAI(data.ml_explanation, data.ml_prediction);

        // Claims
        const claimsContainer = $('claims-container');
        if (claimsContainer) {
            const claims = Array.isArray(data.claims) ? data.claims : [];
            claimsContainer.innerHTML = claims.length
                ? claims
                      .map(
                          (claim, i) => `
                <div class="flex items-start gap-4 p-4 bg-surface-container-lowest rounded border border-outline-variant">
                    <div class="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold text-xs shrink-0">${i + 1}</div>
                    <p class="text-body-sm text-on-surface">${this.escapeHTML(String(claim))}</p>
                </div>
            `
                      )
                      .join('')
                : '<p class="text-body-sm text-on-surface-variant">No individual claims were returned.</p>';
        }

        // Flags
        const flagsList = $('flags-container');
        if (flagsList) {
            let flags = Array.isArray(data.red_flags)
                ? data.red_flags
                : String(data.red_flags || '').split('\n');
            flags = flags
                .map((f) => String(f).replace(/^[-*]\s*/, '').trim())
                .filter(Boolean);

            flagsList.innerHTML = flags.length
                ? flags
                      .map(
                          (f) => `
                <li class="flex gap-3 items-start">
                    <span class="material-symbols-outlined text-error text-lg">dangerous</span>
                    <span class="text-body-sm text-on-surface-variant">${this.escapeHTML(f)}</span>
                </li>
            `
                      )
                      .join('')
                : '<li class="text-body-sm text-on-surface-variant">No red flags returned.</li>';
        }

        // Sources
        const sourcesGrid = $('sources-container');
        if (sourcesGrid) {
            const sources = Array.isArray(data.sources) ? data.sources : [];
            sourcesGrid.innerHTML = sources.length
                ? sources
                      .map((s) => {
                          const source = String(s);
                          return `
                    <button type="button" class="source-card flex items-center gap-4 p-4 bg-surface-container-lowest rounded border border-outline-variant hover:border-primary hover:bg-primary-container transition-all text-left">
                        <div class="w-10 h-10 rounded bg-primary/10 flex items-center justify-center text-primary font-bold font-data-sm text-xs">${this.escapeHTML(
                            source.slice(0, 3).toUpperCase()
                        )}</div>
                        <p class="font-data-sm text-on-surface text-sm">${this.escapeHTML(
                            source
                        )}</p>
                        <span class="material-symbols-outlined ml-auto text-sm text-on-surface-variant">open_in_new</span>
                    </button>
                `;
                      })
                      .join('')
                : '<p class="text-body-sm text-on-surface-variant">No sources returned.</p>';

            sourcesGrid.querySelectorAll('.source-card').forEach((card) => {
                card.addEventListener('click', () =>
                    this.showToast('Source link recorded from analysis.')
                );
            });
        }
    },

    renderXAI(explanation, mlPred) {
        const xaiPanel = $('xai-panel');
        if (!xaiPanel) return;

        const summaryEl = $('xai-summary-text');
        const fakeContainer = $('xai-fake-signals');
        const realContainer = $('xai-real-signals');
        const chipsContainer = $('xai-token-chips');

        if (!explanation || !explanation.token_weights || explanation.token_weights.length === 0) {
            if (summaryEl) {
                summaryEl.innerText =
                    'LIME local explanation is currently unavailable for this text segment or the model is running in heuristic-only mode.';
            }
            if (fakeContainer) fakeContainer.innerHTML = '<span class="text-body-sm text-on-surface-variant italic">No dominant misinformation tokens</span>';
            if (realContainer) realContainer.innerHTML = '<span class="text-body-sm text-on-surface-variant italic">No dominant credibility tokens</span>';
            if (chipsContainer) chipsContainer.innerHTML = '';
            return;
        }

        if (summaryEl) {
            summaryEl.innerText = explanation.summary || 'LIME local surrogate model analyzed token impacts.';
        }

        // Render fake signals
        if (fakeContainer) {
            const fakeWords = Array.isArray(explanation.fake_signals) ? explanation.fake_signals : [];
            fakeContainer.innerHTML = fakeWords.length
                ? fakeWords
                      .map((word) => {
                          const wItem = explanation.token_weights.find((t) => t.word === word) || {};
                          const impact = wItem.impact_percent ? `+${wItem.impact_percent}%` : '+Fake';
                          return `<span class="xai-chip xai-chip-fake"><span>${this.escapeHTML(word)}</span><small class="font-bold opacity-80">${impact}</small></span>`;
                      })
                      .join('')
                : '<span class="text-body-sm text-on-surface-variant italic">No dominant misinformation tokens detected</span>';
        }

        // Render real signals
        if (realContainer) {
            const realWords = Array.isArray(explanation.real_signals) ? explanation.real_signals : [];
            realContainer.innerHTML = realWords.length
                ? realWords
                      .map((word) => {
                          const wItem = explanation.token_weights.find((t) => t.word === word) || {};
                          const impact = wItem.impact_percent ? `-${wItem.impact_percent}%` : '-Real';
                          return `<span class="xai-chip xai-chip-real"><span>${this.escapeHTML(word)}</span><small class="font-bold opacity-80">${impact}</small></span>`;
                      })
                      .join('')
                : '<span class="text-body-sm text-on-surface-variant italic">No dominant credibility tokens detected</span>';
        }

        // Render all token chips distribution
        if (chipsContainer) {
            chipsContainer.innerHTML = explanation.token_weights
                .map((token) => {
                    const isFake = token.polarity === 'fake' || token.weight > 0;
                    const chipClass = isFake ? 'xai-chip-fake' : 'xai-chip-real';
                    const sign = isFake ? '+' : '-';
                    const impact = token.impact_percent ? `${sign}${token.impact_percent}%` : `${sign}${Math.abs(token.weight).toFixed(3)}`;
                    return `<span class="xai-chip ${chipClass}"><span>${this.escapeHTML(token.word)}</span><small class="font-bold opacity-90">${impact}</small></span>`;
                })
                .join('');
        }
    },
};

window.$ = $;
window.FactGuardUI = FactGuardUI;

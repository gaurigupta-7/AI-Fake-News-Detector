/**
 * FactGuard Main Orchestrator
 * Connects UI, Auth, and API interactions.
 */

const FactGuardApp = {
    init() {
        this.claimInput = $('claim-input');
        this.initCharCounter();
        this.bindEvents();
        this.bindExampleChips();
        FactGuardAuth.init();
    },

    initCharCounter() {
        if (!this.claimInput) return;
        const counter = document.createElement('span');
        counter.id = 'char-counter';
        counter.className = 'font-data-sm text-on-surface-variant';
        counter.textContent = '0 characters';
        this.claimInput.parentElement.appendChild(counter);

        const updateCounter = () => {
            const length = this.claimInput.value.length;
            counter.textContent = `${length.toLocaleString()} characters`;
            counter.classList.toggle('text-error', length > 12000);
        };

        this.claimInput.addEventListener('input', updateCounter);
        this.updateCounter = updateCounter;
    },

    bindEvents() {
        // Logo click -> scroll top
        $('logo-button')?.addEventListener('click', () => {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });

        // Smooth scroll anchors
        document.querySelectorAll('a[href^="#"]').forEach((link) => {
            link.addEventListener('click', (event) => {
                const target = link.getAttribute('href');
                if (!target || target === '#') {
                    event.preventDefault();
                    window.scrollTo({ top: 0, behavior: 'smooth' });
                    return;
                }
                const el = document.querySelector(target);
                if (el) {
                    event.preventDefault();
                    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            });
        });

        // Global search
        $('global-search')?.addEventListener('keydown', (event) => {
            if (event.key !== 'Enter') return;
            const query = event.target.value.trim().toLowerCase();
            if (!query) {
                FactGuardUI.showToast('Type a section or keyword to search.');
                return;
            }

            const sections = [
                ['analysis', '#results-area'],
                ['result', '#results-area'],
                ['source', '#results-area'],
                ['verified', '#results-area'],
                ['how', '#how-it-works'],
                ['about', '#about'],
                ['history', '#history-area'],
            ];
            const match = sections.find(
                ([keyword]) => keyword.includes(query) || query.includes(keyword)
            );

            if (match) {
                const target = document.querySelector(match[1]);
                if (target) {
                    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                    FactGuardUI.showToast(`Opened ${match[0]}.`, 'success');
                }
            } else {
                FactGuardUI.showToast(`No section found for "${query}".`);
            }
        });

        // Notifications
        $('notification-btn')?.addEventListener('click', (event) => {
            event.stopPropagation();
            $('profile-menu')?.classList.add('hidden');
            $('notification-panel')?.classList.toggle('hidden');
        });

        $('clear-notifications')?.addEventListener('click', () => {
            const list = $('notification-list');
            if (list) {
                list.innerHTML =
                    '<p class="text-sm text-on-surface-variant p-3">No new notifications.</p>';
            }
            $('notification-dot')?.classList.add('hidden');
            FactGuardUI.showToast('Notifications cleared.', 'success');
        });

        // Profile Menu
        $('profile-btn')?.addEventListener('click', (event) => {
            event.stopPropagation();
            $('notification-panel')?.classList.add('hidden');
            $('profile-menu')?.classList.toggle('hidden');
        });

        document.querySelectorAll('.profile-action').forEach((button) => {
            button.addEventListener('click', () => {
                const action = button.dataset.profileAction;
                if (action === 'theme') {
                    document.documentElement.classList.toggle('dark');
                    FactGuardUI.showToast('Theme preference toggled.', 'success');
                } else if (action === 'settings') {
                    FactGuardUI.showToast('Settings saved.');
                }
                FactGuardUI.closeMenus();
            });
        });

        document.addEventListener('click', (event) => {
            if (
                !event.target.closest('#notification-panel') &&
                !event.target.closest('#notification-btn') &&
                !event.target.closest('#profile-menu') &&
                !event.target.closest('#profile-btn')
            ) {
                FactGuardUI.closeMenus();
            }
        });

        // File upload
        $('attach-file-btn')?.addEventListener('click', () => $('file-input')?.click());

        $('file-input')?.addEventListener('change', async (event) => {
            const file = event.target.files?.[0];
            if (!file) return;

            if (file.size > 2 * 1024 * 1024) {
                FactGuardUI.showToast('Please choose a file smaller than 2 MB.', 'error');
                event.target.value = '';
                return;
            }

            try {
                const text = await file.text();
                if (this.claimInput) {
                    this.claimInput.value = text;
                    this.updateCounter?.();
                    this.claimInput.focus();
                }
                FactGuardUI.showToast(`${file.name} loaded successfully.`, 'success');
            } catch {
                FactGuardUI.showToast('Could not read this file.', 'error');
            }
            event.target.value = '';
        });

        // URL Scrape Button
        $('scrape-url-btn')?.addEventListener('click', () => this.scrapeURL());

        // Fact Check Trigger
        $('fact-check-btn')?.addEventListener('click', () => this.runFactCheck());

        // History
        $('refresh-history-btn')?.addEventListener('click', () => this.loadHistory());
        $('history-nav-link')?.addEventListener('click', () => this.loadHistory());

        // Footer links
        document.querySelectorAll('footer a').forEach((link) => {
            link.addEventListener('click', (event) => {
                event.preventDefault();
                const title = link.textContent.trim();
                FactGuardUI.showToast(`${title} page is active.`);
            });
        });
    },

    bindExampleChips() {
        document.querySelectorAll('[data-example-claim]').forEach((button) => {
            button.addEventListener('click', () => {
                const val = button.getAttribute('data-example-claim');
                if (val && this.claimInput) {
                    this.claimInput.value = val;
                    this.updateCounter?.();
                    this.claimInput.focus();
                    FactGuardUI.showToast('Example claim inserted.', 'success');
                }
            });
        });
    },

    async scrapeURL() {
        const url = prompt('Enter a news article URL to fact-check:');
        if (!url) return;

        let parsed;
        try {
            parsed = new URL(url);
            if (!/^https?:$/.test(parsed.protocol)) throw new Error();
        } catch {
            FactGuardUI.showToast('Please enter a valid http/https URL.', 'error');
            return;
        }

        if (this.claimInput) {
            this.claimInput.value = 'Fetching article...';
            this.updateCounter?.();
        }

        try {
            const res = await FactGuardAPI.scrape(parsed.href);
            if (res.status === 401) {
                FactGuardAuth.showAuthScreen();
                FactGuardUI.showToast('Session expired. Please log in again.', 'error');
                return;
            }
            if (!res.ok) throw new Error(res.data.error || 'Scraping failed.');

            if (this.claimInput) {
                this.claimInput.value = res.data.text || '';
                this.updateCounter?.();
            }
            FactGuardUI.showToast('Article content extracted.', 'success');
        } catch (err) {
            if (this.claimInput) {
                this.claimInput.value = '';
                this.updateCounter?.();
            }
            FactGuardUI.showToast(err.message || 'Could not scrape URL.', 'error');
        }
    },

    async runFactCheck() {
        const btn = $('fact-check-btn');
        const loading = $('loading-overlay');
        const input = this.claimInput;
        const loadingTexts = document.querySelectorAll('.loading-text-sequence span');

        if (!input || !input.value.trim()) {
            FactGuardUI.showToast('Please paste or type content to verify.', 'error');
            input?.focus();
            return;
        }

        loading?.classList.remove('hidden');
        if (btn) {
            btn.disabled = true;
            btn.classList.add('opacity-70', 'cursor-not-allowed');
        }

        let currentStep = 0;
        const interval = setInterval(() => {
            loadingTexts[currentStep]?.classList.remove('active');
            currentStep = (currentStep + 1) % (loadingTexts.length || 1);
            loadingTexts[currentStep]?.classList.add('active');
        }, 1800);

        try {
            const res = await FactGuardAPI.check(input.value.trim());
            if (res.status === 401) {
                FactGuardAuth.showAuthScreen();
                FactGuardUI.showToast('Session expired. Please log in again.', 'error');
                return;
            }
            if (!res.ok) throw new Error(res.data.error || 'Analysis failed.');

            FactGuardUI.renderResults(res.data);
            FactGuardUI.showToast('Fact-check completed.', 'success');
            this.loadHistory();
        } catch (err) {
            FactGuardUI.showToast(err.message || 'Error running analysis.', 'error');
        } finally {
            clearInterval(interval);
            loading?.classList.add('hidden');
            if (btn) {
                btn.disabled = false;
                btn.classList.remove('opacity-70', 'cursor-not-allowed');
            }
            loadingTexts.forEach((span, i) => span.classList.toggle('active', i === 0));
        }
    },

    async loadHistory() {
        const list = $('history-list');
        const empty = $('history-empty');
        if (!list) return;

        list.innerHTML = '<p class="text-body-sm text-on-surface-variant text-center py-4">Loading history...</p>';

        try {
            const res = await FactGuardAPI.getHistory();
            if (res.status === 401) {
                FactGuardAuth.showAuthScreen();
                return;
            }
            const rows = res.data;
            if (!Array.isArray(rows) || rows.length === 0) {
                list.innerHTML = '';
                empty?.classList.remove('hidden');
                return;
            }
            empty?.classList.add('hidden');

            list.innerHTML = rows
                .map((row) => {
                    const snippet = String(row.article || '').slice(0, 160);
                    return `
                    <div class="flex items-start gap-4 p-4 bg-surface-container-lowest rounded border border-outline-variant" data-history-id="${row.id}">
                        <div class="flex-1 min-w-0">
                            <div class="flex items-center gap-3 mb-1">
                                <span class="font-label-caps text-[10px] font-bold ${FactGuardUI.verdictColor(row.verdict)}">${FactGuardUI.escapeHTML(String(row.verdict))}</span>
                                <span class="font-data-sm text-data-sm text-on-surface-variant">${row.confidence}/100</span>
                                <span class="font-data-sm text-data-sm text-on-surface-variant">${FactGuardUI.escapeHTML(String(row.created_at || ''))}</span>
                            </div>
                            <p class="text-body-sm text-on-surface-variant truncate">${FactGuardUI.escapeHTML(snippet)}${snippet.length >= 160 ? '…' : ''}</p>
                        </div>
                        <button type="button" class="history-delete-btn text-on-surface-variant hover:text-error transition-colors" data-id="${row.id}" title="Delete" aria-label="Delete this history entry">
                            <span class="material-symbols-outlined text-lg">delete</span>
                        </button>
                    </div>`;
                })
                .join('');

            list.querySelectorAll('.history-delete-btn').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = btn.dataset.id;
                    try {
                        const delRes = await FactGuardAPI.deleteHistory(id);
                        if (delRes.status === 401) {
                            FactGuardAuth.showAuthScreen();
                            return;
                        }
                        if (!delRes.ok) {
                            FactGuardUI.showToast(delRes.data.error || 'Could not delete.', 'error');
                            return;
                        }
                        btn.closest('[data-history-id]')?.remove();
                        FactGuardUI.showToast('Removed from history.', 'success');
                        if (!list.querySelector('[data-history-id]')) empty?.classList.remove('hidden');
                    } catch {
                        FactGuardUI.showToast('Could not reach server.', 'error');
                    }
                });
            });
        } catch {
            list.innerHTML = '<p class="text-body-sm text-error text-center py-4">Could not load history.</p>';
        }
    },
};

window.FactGuardApp = FactGuardApp;

// Auto-boot upon DOM readiness
document.addEventListener('DOMContentLoaded', () => {
    FactGuardApp.init();
});

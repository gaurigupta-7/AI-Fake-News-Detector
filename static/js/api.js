/**
 * FactGuard API Client
 * Centralized wrapper for backend HTTP requests.
 */

const FactGuardAPI = {
    async request(url, options = {}) {
        const config = {
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                ...(options.headers || {}),
            },
            ...options,
        };

        const response = await fetch(url, config);
        const data = await response.json().catch(() => ({}));

        return {
            ok: response.ok,
            status: response.status,
            data,
        };
    },

    // Accounts
    async signup(username, password) {
        return this.request('/api/signup', {
            method: 'POST',
            body: JSON.stringify({ username, password }),
        });
    },

    async login(username, password) {
        return this.request('/api/login', {
            method: 'POST',
            body: JSON.stringify({ username, password }),
        });
    },

    async logout() {
        return this.request('/api/logout', { method: 'POST' });
    },

    async me() {
        return this.request('/api/me', { method: 'GET' });
    },

    // Analysis
    async check(text) {
        return this.request('/check', {
            method: 'POST',
            body: JSON.stringify({ text }),
        });
    },

    async scrape(url) {
        return this.request('/scrape', {
            method: 'POST',
            body: JSON.stringify({ url }),
        });
    },

    // History
    async getHistory() {
        return this.request('/history', { method: 'GET' });
    },

    async deleteHistory(id) {
        return this.request(`/history/${id}`, { method: 'DELETE' });
    },
};

window.FactGuardAPI = FactGuardAPI;

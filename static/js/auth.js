/**
 * FactGuard Auth Module
 * Handles login, registration, sessions, and authentication views.
 */

const FactGuardAuth = {
    init() {
        this.bindEvents();
        this.checkSession();
    },

    showError(msg) {
        const box = $('auth-error');
        if (box) {
            box.textContent = msg;
            box.classList.remove('hidden');
        }
    },

    clearError() {
        const box = $('auth-error');
        if (box) {
            box.classList.add('hidden');
            box.textContent = '';
        }
    },

    showApp(username) {
        $('auth-screen')?.classList.add('hidden');
        $('app-root')?.classList.remove('hidden');
        const chip = $('user-chip');
        if (chip) chip.textContent = '@' + username;
    },

    showAuthScreen() {
        $('app-root')?.classList.add('hidden');
        $('auth-screen')?.classList.remove('hidden');
    },

    bindEvents() {
        // Toggle signup form
        $('show-signup')?.addEventListener('click', (e) => {
            e.preventDefault();
            this.clearError();
            $('login-form')?.classList.add('hidden');
            $('signup-form')?.classList.remove('hidden');
            $('signup-form')?.classList.add('flex');
            $('show-signup-wrap')?.classList.add('hidden');
            $('show-login-wrap')?.classList.remove('hidden');
        });

        // Toggle login form
        $('show-login')?.addEventListener('click', (e) => {
            e.preventDefault();
            this.clearError();
            $('signup-form')?.classList.add('hidden');
            $('signup-form')?.classList.remove('flex');
            $('login-form')?.classList.remove('hidden');
            $('show-login-wrap')?.classList.add('hidden');
            $('show-signup-wrap')?.classList.remove('hidden');
        });

        // Login submit
        $('login-form')?.addEventListener('submit', async (e) => {
            e.preventDefault();
            this.clearError();
            const username = $('login-username')?.value.trim();
            const password = $('login-password')?.value;
            const btn = $('login-submit');

            if (btn) btn.disabled = true;
            try {
                const res = await FactGuardAPI.login(username, password);
                if (!res.ok) {
                    this.showError(res.data.error || 'Could not log in.');
                    return;
                }
                this.showApp(res.data.username);
                FactGuardUI.showToast(`Welcome back, ${res.data.username}.`, 'success');
                window.FactGuardApp?.loadHistory();
            } catch (err) {
                this.showError('Could not reach the server. Is FactGuard running?');
            } finally {
                if (btn) btn.disabled = false;
            }
        });

        // Signup submit
        $('signup-form')?.addEventListener('submit', async (e) => {
            e.preventDefault();
            this.clearError();
            const username = $('signup-username')?.value.trim();
            const password = $('signup-password')?.value;
            const btn = $('signup-submit');

            if (btn) btn.disabled = true;
            try {
                const res = await FactGuardAPI.signup(username, password);
                if (!res.ok) {
                    this.showError(res.data.error || 'Could not create account.');
                    return;
                }
                this.showApp(res.data.username);
                FactGuardUI.showToast(`Account created. Welcome, ${res.data.username}.`, 'success');
                window.FactGuardApp?.loadHistory();
            } catch (err) {
                this.showError('Could not reach the server. Is FactGuard running?');
            } finally {
                if (btn) btn.disabled = false;
            }
        });

        // Logout
        $('logout-btn')?.addEventListener('click', async () => {
            try {
                await FactGuardAPI.logout();
            } catch {}
            FactGuardUI.closeMenus();
            this.showAuthScreen();
            FactGuardUI.showToast('Logged out successfully.', 'success');
        });
    },

    async checkSession() {
        try {
            const res = await FactGuardAPI.me();
            if (res.ok && res.data.logged_in) {
                this.showApp(res.data.username);
                window.FactGuardApp?.loadHistory();
            } else {
                this.showAuthScreen();
            }
        } catch {
            this.showError('Could not reach the server. Is FactGuard running?');
            this.showAuthScreen();
        }
    },
};

window.FactGuardAuth = FactGuardAuth;

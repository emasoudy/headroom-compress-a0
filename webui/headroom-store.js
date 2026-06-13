import { createStore } from "/js/AlpineStore.js";

export const store = createStore("headroomStore", {
    status: "idle",
    stats: null,
    installed: false,
    version: null,

    init() {
        this.status = "idle";
    },

    async onOpen() {
        this.status = "loading";
        await this.fetchStats();
    },

    cleanup() {
        this.status = "idle";
    },

    async fetchStats() {
        try {
            const resp = await fetch("/api/plugins/headroom_compress/headroom_stats", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({}),
            });
            if (!resp.ok) {
                this.status = "error";
                this._toastError("Failed to load compression stats.");
                return;
            }
            const data = await resp.json();
            this.installed = data.installed || false;
            this.version = data.version || null;
            this.stats = data.stats || null;
            this.status = "ready";
        } catch (e) {
            this.status = "error";
            this._toastError("Failed to load compression stats.");
        }
    },

    async _toastError(msg) {
        try {
            const { toastFrontendError } = await import("/components/notifications/notification-store.js");
            toastFrontendError(msg, "Headroom Compress");
        } catch {
            console.error("[headroom]", msg);
        }
    },

    get totalSaved() {
        return this.stats?.total_tokens_saved || 0;
    },

    get avgRate() {
        const before = this.stats?.total_tokens_before || 0;
        const saved = this.stats?.total_tokens_saved || 0;
        if (!before) return 0;
        return Math.round((saved / before) * 1000) / 10;
    },

    get totalCompressions() {
        return this.stats?.total_compressions || 0;
    },

    get totalEvents() {
        return this.stats?.total_events || 0;
    },

    get recentEvents() {
        return this.stats?.recent_events || [];
    },

    formatTokens(n) {
        if (n >= 1000000) return (n / 1000000).toFixed(1) + "M";
        if (n >= 1000) return (n / 1000).toFixed(1) + "K";
        return String(n);
    },

    formatTime(ts) {
        if (!ts) return "";
        const d = new Date(ts * 1000);
        const now = new Date();
        const diff = (now - d) / 1000;
        if (diff < 60) return "just now";
        if (diff < 3600) return Math.floor(diff / 60) + "m ago";
        if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
        return d.toLocaleDateString();
    },
});

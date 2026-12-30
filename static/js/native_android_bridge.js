/**
 * SkillRock Native Android Bridge (Capacitor 7)
 * Activates ONLY inside the compiled SkillRock Android app (window.Capacitor.isNativePlatform()).
 * Provides:
 *  - Offline StudyHub PDF/Notes Vault (Filesystem + FileProvider native viewer + Share)
 *  - Local Android Exam & Daily Study Reminders (LocalNotifications)
 *  - Hardware Back Button navigation & double-tap exit toast
 *  - Native Network status & Offline Vault modal
 */
(function initSkillRockNativeBridge() {
    "use strict";

    function isNativeAndroid() {
        try {
            return Boolean(
                window.Capacitor &&
                typeof window.Capacitor.isNativePlatform === "function" &&
                window.Capacitor.isNativePlatform()
            );
        } catch (e) {
            return false;
        }
    }

    if (!isNativeAndroid()) return;

    const Cap = window.Capacitor;
    const Plugins = Cap.Plugins || {};
    const PREF_KEY = "skillrock_offline_docs";
    const DAILY_REMINDER_KEY = "skillrock_daily_reminder_on";
    let lastBackPress = 0;
    let bridgeInitialized = false;

    async function showToast(text) {
        try {
            if (Plugins.Toast) {
                await Plugins.Toast.show({ text: String(text), duration: "short" });
                return;
            }
        } catch (e) {}
        console.log("[SkillRock Android]", text);
    }

    async function tapHaptic() {
        try {
            if (Plugins.Haptics) {
                await Plugins.Haptics.impact({ style: "LIGHT" });
            }
        } catch (e) {}
    }

    async function getOfflineDocs() {
        try {
            if (Plugins.Preferences) {
                const res = await Plugins.Preferences.get({ key: PREF_KEY });
                if (res && res.value) {
                    const parsed = JSON.parse(res.value);
                    return Array.isArray(parsed) ? parsed : [];
                }
            }
        } catch (e) {}
        return [];
    }

    async function saveOfflineDocs(docs) {
        try {
            if (Plugins.Preferences) {
                await Plugins.Preferences.set({
                    key: PREF_KEY,
                    value: JSON.stringify(docs || [])
                });
            }
        } catch (e) {}
    }

    function blobToBase64(blob) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onerror = reject;
            reader.onload = () => {
                const dataUrl = String(reader.result || "");
                const idx = dataUrl.indexOf(",");
                resolve(idx >= 0 ? dataUrl.slice(idx + 1) : dataUrl);
            };
            reader.readAsDataURL(blob);
        });
    }

    async function saveMaterialOffline(cardEl, btnEl) {
        if (!Plugins.Filesystem) {
            await showToast("Device filesystem plugin unavailable.");
            return;
        }
        const matId = cardEl.getAttribute("data-material-id");
        const title = cardEl.getAttribute("data-title") || "Study Material";
        const subject = cardEl.getAttribute("data-subject") || "StudyHub";
        const sizeLabel = cardEl.getAttribute("data-size") || "";
        const mimeType = cardEl.getAttribute("data-mime") || "application/pdf";
        const ext = (cardEl.getAttribute("data-ext") || "pdf").replace(/[^a-z0-9]/gi, "").toLowerCase() || "pdf";
        const jsonUrl = cardEl.getAttribute("data-json-url");
        if (!jsonUrl) return;

        const origHtml = btnEl.innerHTML;
        btnEl.disabled = true;
        btnEl.textContent = "Saving...";

        try {
            const metaResp = await fetch(jsonUrl, { credentials: "same-origin", headers: { Accept: "application/json" } });
            const meta = await metaResp.json();
            if (!meta || !meta.ok || !meta.download_url) {
                throw new Error((meta && meta.error) || "Download link unavailable.");
            }
            const fileResp = await fetch(meta.download_url);
            if (!fileResp.ok) throw new Error("Failed to download file (" + fileResp.status + ")");
            const blob = await fileResp.blob();
            const b64 = await blobToBase64(blob);

            const safeName = title.replace(/[^a-z0-9]+/gi, "_").replace(/^_+|_+$/g, "").slice(0, 40) || "studyhub";
            const relativePath = `studyhub_offline/${safeName}_${matId}.${ext}`;

            await Plugins.Filesystem.writeFile({
                path: relativePath,
                data: b64,
                directory: "DATA",
                recursive: true
            });

            const existing = await getOfflineDocs();
            const filtered = existing.filter(d => String(d.id) !== String(matId));
            filtered.unshift({
                id: matId,
                title,
                subject,
                sizeLabel,
                mimeType,
                fileName: `${safeName}.${ext}`,
                relativePath,
                savedAt: new Date().toISOString()
            });
            await saveOfflineDocs(filtered);
            await tapHaptic();
            await showToast(`Saved "${title}" for offline reading!`);
            decorateStudyHubCards();
        } catch (err) {
            await showToast(err.message || "Could not save file offline.");
            btnEl.disabled = false;
            btnEl.innerHTML = origHtml;
        }
    }

    async function openOfflineDoc(doc) {
        try {
            await tapHaptic();
            if (Plugins.SkillRockNative && Plugins.SkillRockNative.openLocalFile) {
                await Plugins.SkillRockNative.openLocalFile({
                    relativePath: doc.relativePath,
                    mimeType: doc.mimeType || "application/pdf"
                });
                return;
            }
            if (Plugins.Filesystem && Plugins.Share) {
                const uri = await Plugins.Filesystem.getUri({ path: doc.relativePath, directory: "DATA" });
                await Plugins.Share.share({ title: doc.title, url: uri.uri });
            }
        } catch (err) {
            await showToast("Install a PDF/Document viewer or tap Share to open.");
        }
    }

    async function shareOfflineDoc(doc) {
        try {
            if (Plugins.Filesystem && Plugins.Share) {
                const uri = await Plugins.Filesystem.getUri({ path: doc.relativePath, directory: "DATA" });
                await Plugins.Share.share({ title: doc.title || "SkillRock Notes", url: uri.uri });
            }
        } catch (err) {}
    }

    async function openOfflineVaultModal() {
        let modal = document.getElementById("srNativeVaultModal");
        if (!modal) {
            modal = document.createElement("div");
            modal.id = "srNativeVaultModal";
            modal.style.cssText = "position:fixed;inset:0;z-index:11000;background:rgba(2,6,23,0.78);display:flex;align-items:flex-end;justify-content:center;padding:12px;";
            modal.innerHTML = `
                <div style="width:100%;max-width:520px;max-height:82vh;overflow-y:auto;background:var(--bg-card,#0F172A);color:var(--text-main,#F8FAFC);border:1px solid var(--border-color,rgba(148,163,184,0.25));border-radius:18px;padding:18px;">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                        <div>
                            <div style="font-size:1.05rem;font-weight:800;">Offline StudyHub Vault</div>
                            <div id="srNativeVaultDiag" style="font-size:0.75rem;color:var(--text-secondary,#94A3B8);">Stored locally on your Android device</div>
                        </div>
                        <button type="button" id="srCloseVaultBtn" style="border:1px solid var(--border-color);background:var(--bg-elevated,#1E293B);color:var(--text-main,#fff);border-radius:8px;padding:5px 10px;font-weight:700;cursor:pointer;">Close</button>
                    </div>
                    <div id="srNativeVaultBody" style="display:flex;flex-direction:column;gap:8px;"></div>
                </div>
            `;
            document.body.appendChild(modal);
            modal.addEventListener("click", (e) => {
                if (e.target === modal) modal.style.display = "none";
            });
            modal.querySelector("#srCloseVaultBtn").addEventListener("click", () => {
                modal.style.display = "none";
            });
        }
        modal.style.display = "flex";

        const diagEl = document.getElementById("srNativeVaultDiag");
        if (diagEl && Plugins.SkillRockNative && Plugins.SkillRockNative.getDeviceDiagnostics) {
            try {
                const d = await Plugins.SkillRockNative.getDeviceDiagnostics();
                if (d && d.freeMb) {
                    diagEl.textContent = `${d.model || "Android"} • ${d.freeMb} MB free storage`;
                }
            } catch (e) {}
        }

        const bodyEl = document.getElementById("srNativeVaultBody");
        const docs = await getOfflineDocs();
        if (!docs.length) {
            bodyEl.innerHTML = `<div style="padding:18px;text-align:center;color:var(--text-secondary);font-size:0.85rem;">No StudyHub notes saved offline yet. Tap <strong>Save Offline</strong> on any StudyHub document.</div>`;
            return;
        }
        bodyEl.innerHTML = "";
        docs.forEach((doc) => {
            const row = document.createElement("div");
            row.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 12px;border-radius:12px;border:1px solid var(--border-color);background:var(--bg-elevated,#1E293B);";
            row.innerHTML = `
                <div style="min-width:0;flex:1;">
                    <div style="font-weight:700;font-size:0.86rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"></div>
                    <div style="font-size:0.73rem;color:var(--text-secondary);"></div>
                </div>
                <div style="display:flex;gap:6px;flex-shrink:0;">
                    <button type="button" class="btn btn-primary btn-sm" style="padding:5px 10px;font-size:0.75rem;">Open</button>
                    <button type="button" class="btn btn-secondary btn-sm" style="padding:5px 9px;font-size:0.75rem;">Share</button>
                    <button type="button" class="btn btn-secondary btn-sm" style="padding:5px 9px;font-size:0.75rem;color:#F87171;">Del</button>
                </div>
            `;
            row.querySelector("div > div:first-child").textContent = doc.title || "Note";
            row.querySelector("div > div:last-child").textContent = [doc.subject, doc.sizeLabel].filter(Boolean).join(" • ");
            const [openBtn, shareBtn, delBtn] = row.querySelectorAll("button");
            openBtn.onclick = () => openOfflineDoc(doc);
            shareBtn.onclick = () => shareOfflineDoc(doc);
            delBtn.onclick = async () => {
                if (Plugins.Filesystem) {
                    await Plugins.Filesystem.deleteFile({ path: doc.relativePath, directory: "DATA" }).catch(() => {});
                }
                const next = (await getOfflineDocs()).filter(x => String(x.id) !== String(doc.id));
                await saveOfflineDocs(next);
                openOfflineVaultModal();
                decorateStudyHubCards();
            };
            bodyEl.appendChild(row);
        });
    }

    async function ensureNotificationPermission() {
        if (!Plugins.LocalNotifications) {
            await showToast("Notifications plugin unavailable.");
            return false;
        }
        try {
            const check = await Plugins.LocalNotifications.checkPermissions();
            if (check && check.display === "granted") return true;
            const req = await Plugins.LocalNotifications.requestPermissions();
            if (req && req.display === "granted") return true;
            await showToast("Allow notifications in Android settings for reminders.");
            if (Plugins.SkillRockNative && Plugins.SkillRockNative.openNotificationSettings) {
                await Plugins.SkillRockNative.openNotificationSettings();
            }
            return false;
        } catch (e) {
            return false;
        }
    }

    async function scheduleExamReminder(title, subject, startIso, seedId) {
        if (!(await ensureNotificationPermission())) return;
        let triggerAt = new Date(Date.now() + 10 * 1000);
        let msgPrefix = "Reminder set!";
        if (startIso) {
            const startMs = Date.parse(startIso);
            const remindMs = startMs - 15 * 60 * 1000;
            if (!isNaN(remindMs) && remindMs > Date.now() + 15000) {
                triggerAt = new Date(remindMs);
                msgPrefix = "Scheduled 15 min before exam!";
            }
        }
        const nid = Math.abs(String(seedId || title).split("").reduce((a, c) => ((a << 5) - a) + c.charCodeAt(0), 0)) % 900000 + 10000;
        await Plugins.LocalNotifications.schedule({
            notifications: [{
                id: nid,
                title: `SkillRock Exam Alert: ${title}`,
                body: `${subject ? subject + " — " : ""}Tap to open Test Series on SkillRock.`,
                schedule: { at: triggerAt, allowWhileIdle: true },
                channelId: "skillrock_exams"
            }]
        });
        await tapHaptic();
        await showToast(msgPrefix);
    }

    async function toggleDailyReminder(enable) {
        if (!Plugins.LocalNotifications) return false;
        if (enable) {
            if (!(await ensureNotificationPermission())) return false;
            await Plugins.LocalNotifications.schedule({
                notifications: [{
                    id: 8001,
                    title: "SkillRock Daily Study Reminder",
                    body: "Review your StudyHub notes or take a practice test today!",
                    schedule: { on: { hour: 20, minute: 0 }, repeats: true, allowWhileIdle: true },
                    channelId: "skillrock_study"
                }]
            });
            if (Plugins.Preferences) await Plugins.Preferences.set({ key: DAILY_REMINDER_KEY, value: "1" });
            await showToast("Daily 8:00 PM Study Reminder ON");
            return true;
        } else {
            await Plugins.LocalNotifications.cancel({ notifications: [{ id: 8001 }] }).catch(() => {});
            if (Plugins.Preferences) await Plugins.Preferences.set({ key: DAILY_REMINDER_KEY, value: "0" });
            await showToast("Daily Study Reminder OFF");
            return false;
        }
    }

    async function decorateStudyHubCards() {
        const cards = document.querySelectorAll(".sh-card[data-material-id]");
        if (!cards.length) return;
        const docs = await getOfflineDocs();
        const savedMap = new Map(docs.map(d => [String(d.id), d]));

        // Add Offline Vault button in StudyHub header once
        const shHead = document.querySelector(".sh-wrap");
        if (shHead && !document.getElementById("srStudyHubVaultBtn")) {
            const bar = document.createElement("div");
            bar.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 14px;border-radius:12px;border:1px solid rgba(99,102,241,0.35);background:rgba(99,102,241,0.1);margin-bottom:14px;";
            bar.innerHTML = `
                <div style="font-size:0.82rem;font-weight:700;color:var(--text-main);">Android Offline StudyHub Vault (<span id="srVaultCount">0</span> saved)</div>
                <button type="button" id="srStudyHubVaultBtn" class="sh-dl-btn" style="border:none;cursor:pointer;padding:6px 12px;font-size:0.78rem;">Open Vault</button>
            `;
            shHead.insertBefore(bar, shHead.firstChild);
            bar.querySelector("#srStudyHubVaultBtn").addEventListener("click", openOfflineVaultModal);
        }
        const vc = document.getElementById("srVaultCount");
        if (vc) vc.textContent = String(docs.length);

        cards.forEach(card => {
            const matId = String(card.getAttribute("data-material-id"));
            const existingBtn = card.querySelector(".sr-offline-save-btn");
            if (existingBtn) existingBtn.remove();

            const btnRow = card.querySelector(".sh-dl-btn")?.parentElement;
            if (!btnRow) return;
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "sh-dl-btn sr-offline-save-btn";
            btn.style.cssText = "flex:1 1 100%;border:none;cursor:pointer;background:#334155;";

            const savedDoc = savedMap.get(matId);
            if (savedDoc) {
                btn.style.background = "#4F46E5";
                btn.textContent = "Open Offline (Saved)";
                btn.onclick = () => openOfflineDoc(savedDoc);
            } else {
                btn.textContent = "Save Offline";
                btn.onclick = () => saveMaterialOffline(card, btn);
            }
            btnRow.appendChild(btn);
        });
    }

    function decorateTestSeriesCards() {
        const cards = document.querySelectorAll("[data-native-test-id]");
        cards.forEach(card => {
            if (card.querySelector(".sr-native-remind-btn")) return;
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "btn btn-secondary btn-sm sr-native-remind-btn";
            btn.style.cssText = "width:100%;margin-top:6px;font-size:0.78rem;font-weight:700;";
            btn.textContent = "Set Android Exam Reminder";
            btn.onclick = () => scheduleExamReminder(
                card.getAttribute("data-test-title") || "College Test",
                card.getAttribute("data-subject") || "",
                card.getAttribute("data-start-iso") || "",
                card.getAttribute("data-native-test-id") || ""
            );
            const container = card.lastElementChild || card;
            container.appendChild(btn);
        });
    }

    async function decorateProfileAndroidPanel() {
        const wrap = document.querySelector(".sr-profile-wrap");
        if (!wrap || document.getElementById("srProfileAndroidControls")) return;
        const docs = await getOfflineDocs();
        let remOn = false;
        if (Plugins.Preferences) {
            const p = await Plugins.Preferences.get({ key: DAILY_REMINDER_KEY });
            remOn = Boolean(p && p.value === "1");
        }
        const panel = document.createElement("div");
        panel.id = "srProfileAndroidControls";
        panel.className = "sr-prof-card";
        panel.innerHTML = `
            <div class="sr-prof-card-head" style="margin-bottom:12px;padding-bottom:10px;">
                <div style="font-size:1rem;font-weight:800;color:var(--text-main);">SkillRock Android App Tools</div>
                <span style="font-size:0.74rem;font-weight:700;color:#10B981;">Native Mode Active</span>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:8px;">
                <button type="button" id="srAndroidVaultBtn" class="btn btn-primary btn-sm">Offline Vault (${docs.length})</button>
                <button type="button" id="srAndroidDailyBtn" class="btn btn-secondary btn-sm">${remOn ? "Daily Reminder: ON" : "Enable 8 PM Study Reminder"}</button>
                <button type="button" id="srAndroidTestNotifBtn" class="btn btn-secondary btn-sm">Test Notification</button>
                <button type="button" id="srAndroidShareBtn" class="btn btn-secondary btn-sm">Share App</button>
            </div>
        `;
        wrap.insertBefore(panel, wrap.children[1] || null);
        panel.querySelector("#srAndroidVaultBtn").onclick = openOfflineVaultModal;
        const dailyBtn = panel.querySelector("#srAndroidDailyBtn");
        dailyBtn.onclick = async () => {
            remOn = await toggleDailyReminder(!remOn);
            dailyBtn.textContent = remOn ? "Daily Reminder: ON" : "Enable 8 PM Study Reminder";
        };
        panel.querySelector("#srAndroidTestNotifBtn").onclick = async () => {
            if (!(await ensureNotificationPermission())) return;
            await Plugins.LocalNotifications.schedule({
                notifications: [{
                    id: 9901,
                    title: "SkillRock Notifications Active",
                    body: "Exam alerts & StudyHub reminders are ready on this device.",
                    schedule: { at: new Date(Date.now() + 2000) },
                    channelId: "skillrock_exams"
                }]
            });
            await showToast("Notification sent (2s)!");
        };
        panel.querySelector("#srAndroidShareBtn").onclick = async () => {
            if (Plugins.Share) {
                await Plugins.Share.share({
                    title: "SkillRock Campus",
                    text: "Join SkillRock Campus for College Unit Tests & StudyHub Notes!",
                    url: "https://skillrock.in"
                });
            }
        };
    }

    function applyNativeEnhancements() {
        const pwaBanner = document.getElementById("pwaInstallBanner");
        if (pwaBanner) pwaBanner.style.display = "none";
        decorateStudyHubCards();
        decorateTestSeriesCards();
        decorateProfileAndroidPanel();
    }

    function setupGlobalListeners() {
        if (bridgeInitialized) return;
        bridgeInitialized = true;

        // Hardware Back Button handler
        if (Plugins.App && Plugins.App.addListener) {
            Plugins.App.addListener("backButton", () => {
                const vaultModal = document.getElementById("srNativeVaultModal");
                if (vaultModal && vaultModal.style.display === "flex") {
                    vaultModal.style.display = "none";
                    return;
                }
                const chatLayout = document.getElementById("chatLayout");
                const backBtn = document.getElementById("mobileChatBackBtn");
                if (chatLayout && chatLayout.classList.contains("mobile-thread-open") && backBtn) {
                    backBtn.click();
                    return;
                }
                if (window.history.length > 1 && window.location.pathname !== "/learning/courses" && window.location.pathname !== "/") {
                    window.history.back();
                    return;
                }
                const now = Date.now();
                if (now - lastBackPress < 2000) {
                    Plugins.App.exitApp();
                } else {
                    lastBackPress = now;
                    showToast("Press back again to exit SkillRock");
                }
            });
        }

        // Network offline ribbon
        if (Plugins.Network && Plugins.Network.addListener) {
            const updateOfflineBanner = (connected) => {
                let bar = document.getElementById("srAndroidOfflineRibbon");
                if (!connected) {
                    if (!bar) {
                        bar = document.createElement("div");
                        bar.id = "srAndroidOfflineRibbon";
                        bar.style.cssText = "position:fixed;top:0;left:0;right:0;z-index:10900;background:#B45309;color:#fff;padding:8px 12px;font-size:0.8rem;font-weight:700;display:flex;justify-content:space-between;align-items:center;";
                        bar.innerHTML = `<span>Offline — Limited connection</span><button type="button" style="border:1px solid rgba(255,255,255,0.5);background:rgba(0,0,0,0.25);color:#fff;border-radius:8px;padding:4px 10px;font-size:0.75rem;font-weight:700;">Offline Vault</button>`;
                        bar.querySelector("button").onclick = openOfflineVaultModal;
                        document.body.appendChild(bar);
                    }
                } else if (bar) {
                    bar.remove();
                }
            };
            Plugins.Network.getStatus().then(s => updateOfflineBanner(s.connected)).catch(() => {});
            Plugins.Network.addListener("networkStatusChange", s => updateOfflineBanner(s.connected));
        }

        window.addEventListener("skillrock:navigated", applyNativeEnhancements);
        window.addEventListener("skillrock:page-ready", applyNativeEnhancements);
        window.addEventListener("popstate", () => setTimeout(applyNativeEnhancements, 120));
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => {
            setupGlobalListeners();
            applyNativeEnhancements();
        });
    } else {
        setupGlobalListeners();
        applyNativeEnhancements();
    }
})();

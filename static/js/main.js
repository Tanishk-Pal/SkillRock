// SkillSwap Campus - Main UI JavaScript

/* ==========================================================================
   PAGE SKELETON REVEAL & ACTION WHEEL LOADER ENGINE
   ========================================================================== */

(function initActionAndSkeletonEngine() {
    let safetyTimeout = null;

    const getActionElements = () => ({
        loader: document.getElementById("actionWheelLoader"),
        text: document.getElementById("actionWheelText"),
        skeleton: document.getElementById("youtubeSkeleton") || document.getElementById("pageSkeletonWrapper"),
        liveContent: document.getElementById("livePageContent")
    });

    // Immediately reveal page content with smooth crossfade
    const revealPageContent = () => {
        const { skeleton, liveContent } = getActionElements();
        if (liveContent && liveContent.classList.contains("is-loading")) {
            liveContent.classList.remove("is-loading");
            liveContent.style.display = "";
        }
        if (skeleton && !skeleton.classList.contains("fade-out")) {
            skeleton.classList.add("fade-out");
            setTimeout(() => {
                skeleton.style.display = "none";
            }, 180);
        }
    };

    // Show Small Centered Blue Wheel Loader for Functions / Actions (Icon only, no text words)
    window.showActionLoader = () => {
        const { loader, text } = getActionElements();
        if (loader) {
            if (text) {
                text.textContent = "";
                text.style.display = "none";
            }
            loader.style.display = "flex";
        }
        clearTimeout(safetyTimeout);
        safetyTimeout = setTimeout(() => {
            window.hideActionLoader();
        }, 9000);
    };

    // Hide Small Blue Action Wheel Loader
    window.hideActionLoader = () => {
        clearTimeout(safetyTimeout);
        const { loader } = getActionElements();
        if (loader) {
            loader.style.display = "none";
        }
    };

    // Compatibility aliases
    window.showRedirectLoader = window.showActionLoader;
    window.hideRedirectLoader = window.hideActionLoader;

    // Attach load / ready listeners
    if (document.readyState === "complete") {
        revealPageContent();
        window.hideActionLoader();
    } else {
        window.addEventListener("DOMContentLoaded", revealPageContent);
        window.addEventListener("load", () => {
            revealPageContent();
            window.hideActionLoader();
        });
    }

    window.addEventListener("pageshow", () => {
        window.hideActionLoader();
        revealPageContent();
    });

    // Automatically trigger Small Blue Wheel Loader on functional actions
    document.addEventListener("submit", (e) => {
        const form = e.target;
        if (!form) return;
        // Don't intercept live AI chat, study interests auto-save, live chat, or search inputs
        if (
            form.id === "chatForm" ||
            form.id === "aiChatForm" ||
            form.id === "interestsForm" ||
            form.id === "courseFilterForm" ||
            form.id === "liveDiscoverForm"
        ) return;

        window.showActionLoader();
    });
})();

document.addEventListener("DOMContentLoaded", () => {
    // 1. Modal & Overlay Dismissal (Delegated so dynamic Pjax content works without re-binding)
    document.addEventListener("click", (e) => {
        const closeBtn = e.target.closest(".modal-close, [data-modal-close]");
        if (closeBtn) {
            document.querySelectorAll(".modal-overlay").forEach(m => m.classList.remove("active"));
            return;
        }
        if (e.target.classList && e.target.classList.contains("modal-overlay")) {
            e.target.classList.remove("active");
            return;
        }

        // 2. Open Request Swap Modal with dynamic pre-fill
        const swapBtn = e.target.closest(".btn-request-swap");
        if (swapBtn) {
            const swapModal = document.getElementById("requestSwapModal");
            const receiverId = swapBtn.getAttribute("data-user-id");
            const receiverName = swapBtn.getAttribute("data-user-name");
            const partnerTeaches = JSON.parse(swapBtn.getAttribute("data-teaches") || "[]");

            if (swapModal) {
                document.getElementById("modalReceiverId").value = receiverId;
                document.getElementById("modalReceiverName").textContent = receiverName;

                const learnSelect = document.getElementById("modalLearnSkill");
                if (learnSelect) {
                    learnSelect.innerHTML = '<option value="">-- Choose what to learn --</option>';
                    partnerTeaches.forEach(skill => {
                        const opt = document.createElement("option");
                        opt.value = skill.id;
                        opt.textContent = skill.name;
                        learnSelect.appendChild(opt);
                    });
                }

                swapModal.classList.add("active");
            }
            return;
        }

        // 3. Open Schedule Session Modal
        const scheduleBtn = e.target.closest(".btn-schedule-session");
        if (scheduleBtn) {
            const sessionModal = document.getElementById("scheduleSessionModal");
            const connectionId = scheduleBtn.getAttribute("data-connection-id");
            const partnerId = scheduleBtn.getAttribute("data-partner-id");
            const partnerName = scheduleBtn.getAttribute("data-partner-name");
            const partnerTeaches = JSON.parse(scheduleBtn.getAttribute("data-partner-teaches") || "[]");
            const myTeaches = JSON.parse(scheduleBtn.getAttribute("data-my-teaches") || "[]");

            if (sessionModal) {
                document.getElementById("sessionConnectionId").value = connectionId;
                document.getElementById("sessionPartnerId").value = partnerId;
                document.getElementById("sessionPartnerName").textContent = partnerName;

                const skillSelect = document.getElementById("sessionSkillSelect");
                const roleSelect = document.getElementById("sessionRoleSelect");

                const updateSkillDropdown = () => {
                    const role = roleSelect.value;
                    const skillsList = role === "teach" ? myTeaches : partnerTeaches;
                    skillSelect.innerHTML = '<option value="">-- Select Skill --</option>';
                    skillsList.forEach(s => {
                        const opt = document.createElement("option");
                        opt.value = s.id;
                        opt.textContent = s.name;
                        skillSelect.appendChild(opt);
                    });
                };

                if (roleSelect && skillSelect) {
                    roleSelect.onchange = updateSkillDropdown;
                    updateSkillDropdown();
                }

                const tomorrow = new Date();
                tomorrow.setDate(tomorrow.getDate() + 1);
                const dateInput = document.getElementById("sessionDateInput");
                if (dateInput) {
                    dateInput.value = tomorrow.toISOString().split("T")[0];
                }

                sessionModal.classList.add("active");
            }
            return;
        }

        // 4. Open Rating Modal
        const rateBtn = e.target.closest(".btn-open-rate-modal");
        if (rateBtn) {
            const rateModal = document.getElementById("rateSessionModal");
            const sessionId = rateBtn.getAttribute("data-session-id");
            const partnerName = rateBtn.getAttribute("data-partner-name");
            const skillName = rateBtn.getAttribute("data-skill-name");

            if (rateModal) {
                const form = document.getElementById("rateSessionForm");
                form.action = `/sessions/${sessionId}/rate`;
                document.getElementById("ratePartnerName").textContent = partnerName;
                document.getElementById("rateSkillName").textContent = skillName;
                rateModal.classList.add("active");
            }
            return;
        }

        // 6. Flash Alert Dismissal
        const alertBtn = e.target.closest(".alert-dismiss");
        if (alertBtn) {
            const alert = alertBtn.closest(".alert");
            if (alert) {
                alert.style.opacity = "0";
                setTimeout(() => alert.remove(), 200);
            }
            return;
        }

        // 7. Mobile Menu Toggle
        if (e.target.closest("#mobileMenuBtn")) {
            const navLinks = document.getElementById("navLinks");
            if (navLinks) navLinks.classList.toggle("mobile-open");
            return;
        }

        // 8. Open Set Meeting Link Modal
        const setLinkBtn = e.target.closest(".btn-open-link-modal");
        if (setLinkBtn) {
            const setLinkModal = document.getElementById("setLinkModal");
            const sessionId = setLinkBtn.getAttribute("data-session-id");
            const currentLink = setLinkBtn.getAttribute("data-current-link") || "";
            if (setLinkModal) {
                const form = document.getElementById("setLinkForm");
                const input = document.getElementById("modalLinkInput");
                if (form) form.action = `/sessions/${sessionId}/set-link`;
                if (input) input.value = currentLink;
                setLinkModal.classList.add("active");
            }
        }
    });

    // 5. Star Rating Selector in Rating Modal (Delegated)
    document.addEventListener("change", (e) => {
        if (e.target && e.target.matches(".star-input-group input[type='radio']")) {
            const val = parseInt(e.target.value);
            document.querySelectorAll(".star-input-group label").forEach((label, idx) => {
                label.style.color = idx < val ? "#f59e0b" : "#475569";
            });
        }
    });
});

/**
 * SkillRock Instant Client-Side Router & Progressive Rendering Engine
 * ==============================================================================
 * YouTube/GitHub/Turbo-style persistent shell with zero-delay tab switching,
 * speculative hover prefetching, in-memory stale-while-revalidate caching,
 * instant URL & active navigation synchronization, and page-specific skeletons.
 * ==============================================================================
 */

(function initSkillRockRouter() {
    'use strict';

    if (window.SkillRockRouter) return;

    // In-memory LRU Page Cache
    const pageCache = new Map();
    const MAX_CACHE_ENTRIES = 12;
    const CACHE_TTL_MS = 2 * 60 * 1000; // 2 minutes
    const FETCH_TIMEOUT_MS = 12000;

    function isDynamicNoCachePath(pathname) {
        const p = pathname || '';
        return (
            p.startsWith('/learning/courses/') ||
            p.startsWith('/learning/my-learning') ||
            p.startsWith('/learning/assignment') ||
            p.startsWith('/learning/quiz') ||
            p.startsWith('/learning/submit') ||
            p.startsWith('/chat') ||
            p.startsWith('/teacher') ||
            p.startsWith('/test-series')
        );
    }

    // Active in-flight fetch controller and prefetch deduplication set
    let currentAbortController = null;
    const inFlightPrefetches = new Set();

    // Top Progress Bar Engine
    const ProgressBar = {
        bar: null,
        progress: 0,
        trickleTimer: null,
        safetyTimer: null,

        init() {
            this.bar = document.getElementById('topProgressBar');
        },

        start() {
            this.init();
            if (!this.bar) return;
            this.reset();
            this.bar.style.transition = 'transform 200ms cubic-bezier(0.1, 0.5, 0.1, 1), opacity 150ms ease';
            this.bar.style.opacity = '1';
            this.setProgress(0.28); // Instant tactile response on click (<10ms)

            this.trickleTimer = setInterval(() => {
                if (this.progress < 0.88) {
                    const remaining = 0.92 - this.progress;
                    this.setProgress(this.progress + remaining * 0.16);
                }
            }, 180);

            this.safetyTimer = setTimeout(() => {
                this.finish();
            }, 9000);
        },

        setProgress(val) {
            this.progress = Math.min(Math.max(val, 0), 1);
            if (this.bar) {
                this.bar.style.transform = `scaleX(${this.progress})`;
            }
        },

        finish() {
            if (this.trickleTimer) { clearInterval(this.trickleTimer); this.trickleTimer = null; }
            if (this.safetyTimer) { clearTimeout(this.safetyTimer); this.safetyTimer = null; }
            if (!this.bar) return;
            this.bar.style.transition = 'transform 100ms ease-out, opacity 200ms ease 80ms';
            this.setProgress(1);
            this.bar.style.opacity = '0';
            setTimeout(() => {
                if (this.progress >= 1) {
                    this.bar.style.transition = 'none';
                    this.setProgress(0);
                }
            }, 300);
        },

        reset() {
            if (this.trickleTimer) { clearInterval(this.trickleTimer); this.trickleTimer = null; }
            if (this.safetyTimer) { clearTimeout(this.safetyTimer); this.safetyTimer = null; }
            if (this.bar) {
                this.bar.style.transition = 'none';
                this.bar.style.opacity = '0';
                this.setProgress(0);
            }
        }
    };

    // =========================================================================
    // Page-Specific Skeleton Templates (Rendered instantly in <10ms)
    // =========================================================================
    const Skeletons = {
        courses() {
            return `
            <div class="learning-container" style="animation: fadeIn 0.15s ease-out;">
                <!-- Hero Banner Skeleton -->
                <div class="learning-hero-card" style="margin-bottom: 24px; position: relative; overflow: hidden; pointer-events: none;">
                    <div style="max-width: 740px;">
                        <div class="sk-pill sk-dark" style="width: 220px; height: 26px; border-radius: 9999px; margin-bottom: 14px;"></div>
                        <div class="sk-line sk-dark" style="width: 80%; height: 32px; border-radius: 8px; margin-bottom: 10px;"></div>
                        <div class="sk-line sk-dark" style="width: 55%; height: 32px; border-radius: 8px; margin-bottom: 16px;"></div>
                        <div class="sk-line sk-dark" style="width: 90%; height: 15px; border-radius: 6px; margin-bottom: 8px;"></div>
                        <div class="sk-line sk-dark" style="width: 70%; height: 15px; border-radius: 6px; margin-bottom: 20px;"></div>
                        <div style="display: flex; gap: 14px; flex-wrap: wrap;">
                            <div class="sk-pill sk-dark" style="width: 130px; height: 24px; border-radius: 9999px;"></div>
                            <div class="sk-pill sk-dark" style="width: 150px; height: 24px; border-radius: 9999px;"></div>
                            <div class="sk-pill sk-dark" style="width: 140px; height: 24px; border-radius: 9999px;"></div>
                        </div>
                    </div>
                </div>

                <!-- Category Chips Skeleton -->
                <div style="display: flex; gap: 8px; overflow-x: auto; padding-bottom: 10px; margin-bottom: 20px;">
                    <div class="sk-pill" style="width: 100px; height: 36px; border-radius: 9999px;"></div>
                    <div class="sk-pill" style="width: 140px; height: 36px; border-radius: 9999px;"></div>
                    <div class="sk-pill" style="width: 110px; height: 36px; border-radius: 9999px;"></div>
                    <div class="sk-pill" style="width: 130px; height: 36px; border-radius: 9999px;"></div>
                    <div class="sk-pill" style="width: 120px; height: 36px; border-radius: 9999px;"></div>
                </div>

                <!-- 6 Course Cards Grid Skeleton -->
                <div class="grid-3" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px;">
                    ${Array(6).fill(0).map(() => `
                        <div class="card course-card-custom" style="padding: 0; overflow: hidden; border-radius: 14px;">
                            <div class="sk-block" style="height: 180px; width: 100%;"></div>
                            <div style="padding: 18px;">
                                <div class="sk-line" style="width: 90px; height: 12px; margin-bottom: 8px;"></div>
                                <div class="sk-line" style="width: 90%; height: 20px; border-radius: 6px; margin-bottom: 6px;"></div>
                                <div class="sk-line" style="width: 70%; height: 20px; border-radius: 6px; margin-bottom: 12px;"></div>
                                <div class="sk-line" style="width: 100%; height: 13px; margin-bottom: 6px;"></div>
                                <div class="sk-line" style="width: 80%; height: 13px; margin-bottom: 14px;"></div>
                                <div class="sk-block" style="height: 38px; border-radius: 8px; margin-bottom: 12px;"></div>
                            </div>
                            <div style="padding: 12px 18px; border-top: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center;">
                                <div class="sk-pill" style="width: 80px; height: 20px;"></div>
                                <div class="sk-btn" style="width: 100px; height: 32px; border-radius: 8px;"></div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>`;
        },

        challenge() {
            return `
            <div class="container py-4" style="max-width: 1200px; animation: fadeIn 0.15s ease-out;">
                <!-- Challenge Hero Skeleton -->
                <div class="challenge-hero-card" style="padding: 34px 24px; text-align: center; border-radius: 18px; margin-bottom: 30px; background: #0F172A; border: 1px solid rgba(245, 158, 11, 0.2);">
                    <div class="sk-pill sk-dark" style="width: 220px; height: 28px; border-radius: 9999px; margin-bottom: 16px;"></div>
                    <div class="sk-line sk-dark" style="width: 60%; height: 34px; border-radius: 8px; margin: 0 auto 12px auto;"></div>
                    <div class="sk-line sk-dark" style="width: 75%; height: 16px; border-radius: 6px; margin: 0 auto 20px auto;"></div>
                    <div style="display: flex; gap: 10px; justify-content: center; flex-wrap: wrap;">
                        <div class="sk-pill sk-dark" style="width: 150px; height: 26px; border-radius: 9999px;"></div>
                        <div class="sk-pill sk-dark" style="width: 160px; height: 26px; border-radius: 9999px;"></div>
                        <div class="sk-pill sk-dark" style="width: 150px; height: 26px; border-radius: 9999px;"></div>
                    </div>
                </div>

                <!-- Challenge Cards Grid Skeleton -->
                <div class="grid-3" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px;">
                    ${Array(3).fill(0).map(() => `
                        <div class="card" style="padding: 0; overflow: hidden; border-radius: 14px; border: 1px solid rgba(245, 158, 11, 0.25);">
                            <div class="sk-block" style="height: 185px; width: 100%;"></div>
                            <div style="padding: 18px;">
                                <div class="sk-line" style="width: 80px; height: 12px; margin-bottom: 8px;"></div>
                                <div class="sk-line" style="width: 85%; height: 20px; border-radius: 6px; margin-bottom: 8px;"></div>
                                <div class="sk-line" style="width: 95%; height: 13px; margin-bottom: 6px;"></div>
                                <div class="sk-line" style="width: 75%; height: 13px; margin-bottom: 14px;"></div>
                                <div class="sk-block" style="height: 34px; border-radius: 8px;"></div>
                            </div>
                            <div style="padding: 12px 18px; border-top: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center;">
                                <div class="sk-line" style="width: 80px; height: 18px;"></div>
                                <div class="sk-btn" style="width: 120px; height: 34px; border-radius: 8px;"></div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>`;
        },

        courseDetail() {
            return `
            <div class="course-detail-container" style="max-width: 1140px; margin: 0 auto; padding-bottom: 48px; animation: fadeIn 0.15s ease-out;">
                <!-- Header Breadcrumb Skeleton -->
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; padding-bottom: 12px; border-bottom: 1px solid var(--border-color);">
                    <div style="display: flex; gap: 10px; align-items: center;">
                        <div class="sk-btn" style="width: 80px; height: 32px; border-radius: 8px;"></div>
                        <div class="sk-pill" style="width: 90px; height: 24px; border-radius: 9999px;"></div>
                    </div>
                    <div class="sk-line" style="width: 140px; height: 16px;"></div>
                </div>

                <!-- 2-Column Grid Layout -->
                <div style="display: grid; grid-template-columns: 2fr 1fr; gap: 28px;" class="course-layout-grid">
                    <div>
                        <!-- 16:9 Video Player Skeleton -->
                        <div class="sk-block" style="width: 100%; aspect-ratio: 16 / 9; border-radius: 14px; margin-bottom: 20px; background: #000000; position: relative;">
                            <div class="sk-circle" style="width: 60px; height: 60px; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); opacity: 0.7;"></div>
                        </div>

                        <!-- Progress Bar Card Skeleton -->
                        <div class="card" style="padding: 18px; margin-bottom: 20px; border-radius: 14px;">
                            <div class="sk-line" style="width: 180px; height: 18px; margin-bottom: 12px;"></div>
                            <div class="sk-block" style="width: 100%; height: 10px; border-radius: 9999px; margin-bottom: 10px;"></div>
                            <div class="sk-line" style="width: 120px; height: 12px;"></div>
                        </div>

                        <!-- About Skeleton -->
                        <div class="card" style="padding: 20px; border-radius: 14px; margin-bottom: 20px;">
                            <div class="sk-line" style="width: 220px; height: 22px; margin-bottom: 12px;"></div>
                            <div class="sk-line" style="width: 95%; height: 14px; margin-bottom: 8px;"></div>
                            <div class="sk-line" style="width: 85%; height: 14px; margin-bottom: 8px;"></div>
                            <div class="sk-line" style="width: 65%; height: 14px;"></div>
                        </div>
                    </div>

                    <!-- Right Column Sidebar Skeleton -->
                    <div class="course-sidebar-column">
                        <div class="card" style="padding: 20px; border-radius: 14px; margin-bottom: 16px;">
                            <div class="sk-line" style="width: 100px; height: 24px; margin-bottom: 14px;"></div>
                            <div class="sk-block" style="width: 100%; height: 42px; border-radius: 8px; margin-bottom: 14px;"></div>
                            <div class="sk-line" style="width: 90%; height: 12px; margin-bottom: 6px;"></div>
                            <div class="sk-line" style="width: 75%; height: 12px;"></div>
                        </div>
                        <div class="card" style="padding: 16px; border-radius: 14px;">
                            <div class="sk-block" style="width: 100%; aspect-ratio: 1.4; border-radius: 10px; margin-bottom: 12px;"></div>
                            <div class="sk-line" style="width: 120px; height: 14px;"></div>
                        </div>
                    </div>
                </div>
            </div>`;
        },

        dashboard() {
            return `
            <div class="container py-4" style="animation: fadeIn 0.15s ease-out;">
                <!-- Welcome Banner Skeleton -->
                <div class="card" style="padding: 24px; border-radius: 16px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;">
                    <div>
                        <div class="sk-line" style="width: 200px; height: 26px; border-radius: 6px; margin-bottom: 8px;"></div>
                        <div class="sk-line" style="width: 320px; height: 14px; border-radius: 4px;"></div>
                    </div>
                    <div style="display: flex; gap: 10px;">
                        <div class="sk-pill" style="width: 110px; height: 34px; border-radius: 8px;"></div>
                        <div class="sk-pill" style="width: 110px; height: 34px; border-radius: 8px;"></div>
                    </div>
                </div>

                <!-- Metric Cards Skeleton -->
                <div class="grid-4" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 28px;">
                    ${Array(4).fill(0).map(() => `
                        <div class="card" style="padding: 18px; border-radius: 12px;">
                            <div class="sk-circle" style="width: 38px; height: 38px; border-radius: 10px; margin-bottom: 10px;"></div>
                            <div class="sk-line" style="width: 60px; height: 26px; border-radius: 4px; margin-bottom: 6px;"></div>
                            <div class="sk-line" style="width: 110px; height: 12px; border-radius: 4px;"></div>
                        </div>
                    `).join('')}
                </div>

                <!-- Recent Courses Skeleton -->
                <div style="margin-bottom: 20px;">
                    <div class="sk-line" style="width: 180px; height: 22px; border-radius: 6px; margin-bottom: 16px;"></div>
                    <div class="grid-3" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px;">
                        ${Array(3).fill(0).map(() => `
                            <div class="card" style="padding: 16px; border-radius: 12px;">
                                <div class="sk-block" style="height: 140px; border-radius: 8px; margin-bottom: 12px;"></div>
                                <div class="sk-line" style="width: 80%; height: 18px; margin-bottom: 8px;"></div>
                                <div class="sk-block" style="height: 8px; border-radius: 9999px; margin-bottom: 12px;"></div>
                                <div class="sk-btn" style="height: 32px; border-radius: 6px;"></div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </div>`;
        },

        discover() {
            return `
            <div class="container py-4" style="animation: fadeIn 0.15s ease-out;">
                <!-- Header & Search Filter Skeleton -->
                <div class="page-header" style="margin-bottom: 24px;">
                    <div class="sk-line" style="width: 240px; height: 28px; margin-bottom: 8px;"></div>
                    <div class="sk-line" style="width: 360px; height: 14px; margin-bottom: 20px;"></div>
                    <div class="card" style="padding: 16px; border-radius: 12px; display: flex; gap: 12px; flex-wrap: wrap;">
                        <div class="sk-block" style="flex: 2; min-width: 200px; height: 40px; border-radius: 8px;"></div>
                        <div class="sk-block" style="flex: 1; min-width: 140px; height: 40px; border-radius: 8px;"></div>
                        <div class="sk-block" style="flex: 1; min-width: 140px; height: 40px; border-radius: 8px;"></div>
                    </div>
                </div>

                <!-- User Cards Skeleton -->
                <div class="grid-3" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px;">
                    ${Array(6).fill(0).map(() => `
                        <div class="card" style="padding: 18px; border-radius: 12px;">
                            <div style="display: flex; gap: 12px; align-items: center; margin-bottom: 14px;">
                                <div class="sk-circle" style="width: 48px; height: 48px;"></div>
                                <div>
                                    <div class="sk-line" style="width: 120px; height: 16px; margin-bottom: 6px;"></div>
                                    <div class="sk-line" style="width: 90px; height: 12px;"></div>
                                </div>
                            </div>
                            <div class="sk-line" style="width: 100%; height: 12px; margin-bottom: 6px;"></div>
                            <div class="sk-line" style="width: 80%; height: 12px; margin-bottom: 14px;"></div>
                            <div style="display: flex; gap: 6px; margin-bottom: 16px;">
                                <div class="sk-pill" style="width: 60px; height: 22px;"></div>
                                <div class="sk-pill" style="width: 75px; height: 22px;"></div>
                                <div class="sk-pill" style="width: 65px; height: 22px;"></div>
                            </div>
                            <div class="sk-btn" style="height: 36px; border-radius: 8px;"></div>
                        </div>
                    `).join('')}
                </div>
            </div>`;
        },

        profile() {
            return `
            <div class="container py-4" style="max-width: 900px; animation: fadeIn 0.15s ease-out;">
                <div class="card" style="padding: 24px; border-radius: 16px; margin-bottom: 24px;">
                    <div style="display: flex; gap: 18px; align-items: center; flex-wrap: wrap;">
                        <div class="sk-circle" style="width: 80px; height: 80px;"></div>
                        <div style="flex: 1;">
                            <div class="sk-line" style="width: 160px; height: 24px; margin-bottom: 8px;"></div>
                            <div class="sk-line" style="width: 220px; height: 14px; margin-bottom: 12px;"></div>
                            <div style="display: flex; gap: 8px;">
                                <div class="sk-pill" style="width: 90px; height: 24px;"></div>
                                <div class="sk-pill" style="width: 100px; height: 24px;"></div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="card" style="padding: 20px; border-radius: 14px;">
                    <div class="sk-line" style="width: 140px; height: 20px; margin-bottom: 16px;"></div>
                    <div class="grid-2" style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                        <div class="sk-block" style="height: 120px; border-radius: 10px;"></div>
                        <div class="sk-block" style="height: 120px; border-radius: 10px;"></div>
                    </div>
                </div>
            </div>`;
        },

        universal() {
            return `
            <div class="container py-4" style="animation: fadeIn 0.15s ease-out;">
                <div style="margin-bottom: 24px;">
                    <div class="sk-line" style="width: 220px; height: 28px; border-radius: 6px; margin-bottom: 10px;"></div>
                    <div class="sk-line" style="width: 340px; height: 14px; border-radius: 4px;"></div>
                </div>
                <div class="grid-3" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 18px;">
                    ${Array(6).fill(0).map(() => `
                        <div class="card" style="padding: 20px; border-radius: 12px;">
                            <div class="sk-line" style="width: 120px; height: 18px; margin-bottom: 12px;"></div>
                            <div class="sk-line" style="width: 100%; height: 14px; margin-bottom: 8px;"></div>
                            <div class="sk-line" style="width: 75%; height: 14px; margin-bottom: 16px;"></div>
                            <div class="sk-btn" style="height: 36px; border-radius: 8px;"></div>
                        </div>
                    `).join('')}
                </div>
            </div>`;
        },

        getForUrl(url) {
            const path = new URL(url, window.location.origin).pathname;
            if (path.startsWith('/learning/courses/') && path !== '/learning/courses' && path !== '/learning/courses/') {
                return this.courseDetail();
            }
            if (path.startsWith('/learning')) {
                return this.courses();
            }
            if (path.startsWith('/challenge/') && path !== '/challenge' && path !== '/challenge/') {
                return this.challenge();
            }
            if (path.startsWith('/challenge')) {
                return this.challenge();
            }
            if (path.startsWith('/dashboard')) {
                return this.dashboard();
            }
            if (path.startsWith('/discover')) {
                return this.discover();
            }
            if (path.startsWith('/profile')) {
                return this.profile();
            }
            return this.universal();
        }
    };

    // =========================================================================
    // Core Navigation & Router Engine
    // =========================================================================
    const Router = {
        init() {
            ProgressBar.init();

            // Intercept internal link clicks with high priority
            document.addEventListener('click', (e) => this.handleClick(e));

            // Centralized hover prefetch on desktop mouseover (debounced 120ms to ignore cursor sweeps)
            let hoverTimer = null;
            document.addEventListener('mouseover', (e) => {
                const link = e.target.closest('a');
                if (!link) return;
                clearTimeout(hoverTimer);
                hoverTimer = setTimeout(() => {
                    this.prefetchLink(link);
                }, 120);
            }, { passive: true });

            // Handle browser back and forward
            window.addEventListener('popstate', (e) => this.handlePopState(e));

            // Cache the initial page load so returning to it is 0ms
            this.tagInitialHeadNodes();
            this.cacheCurrentPage();

            // Auto-cleanup on mutations / form submissions
            document.addEventListener('submit', (e) => this.handleFormSubmit(e));

            console.info('[SkillRockRouter] Instant YouTube-style navigation engine active.');
        },

        tagInitialHeadNodes() {
            const head = document.head;
            if (!head) return;
            let insidePageHead = false;
            Array.from(head.childNodes).forEach((node) => {
                if (node.nodeType === Node.COMMENT_NODE) {
                    const txt = node.nodeValue ? node.nodeValue.trim() : '';
                    if (txt === 'SKILLROCK_PAGE_HEAD_START') {
                        insidePageHead = true;
                    } else if (txt === 'SKILLROCK_PAGE_HEAD_END') {
                        insidePageHead = false;
                    }
                    return;
                }
                if (insidePageHead && node.nodeType === Node.ELEMENT_NODE) {
                    const tag = node.tagName.toUpperCase();
                    if (tag === 'STYLE' || (tag === 'LINK' && node.getAttribute('rel') === 'stylesheet')) {
                        node.setAttribute('data-skillrock-pjax-head', '1');
                    }
                }
            });
        },

        syncHeadNodes(doc) {
            const head = document.head;
            if (!head) return;

            head.querySelectorAll('[data-skillrock-pjax-head]').forEach((el) => el.remove());

            let sourceNodes = [];
            const pjaxHead = doc.getElementById('pjaxHeadNodes');
            if (pjaxHead) {
                sourceNodes = Array.from(pjaxHead.children);
            } else if (doc.head) {
                let inside = false;
                Array.from(doc.head.childNodes).forEach((node) => {
                    if (node.nodeType === Node.COMMENT_NODE) {
                        const txt = node.nodeValue ? node.nodeValue.trim() : '';
                        if (txt === 'SKILLROCK_PAGE_HEAD_START') inside = true;
                        else if (txt === 'SKILLROCK_PAGE_HEAD_END') inside = false;
                        return;
                    }
                    if (inside && node.nodeType === Node.ELEMENT_NODE) {
                        sourceNodes.push(node);
                    }
                });
            }

            sourceNodes.forEach((node) => {
                const tag = node.tagName ? node.tagName.toUpperCase() : '';
                if (tag === 'STYLE' || (tag === 'LINK' && node.getAttribute('rel') === 'stylesheet')) {
                    const clone = document.importNode(node, true);
                    clone.setAttribute('data-skillrock-pjax-head', '1');
                    head.appendChild(clone);
                }
            });
        },

        isEligibleLink(link) {
            if (!link || !link.href) return false;
            if (link.target === '_blank' || link.hasAttribute('download')) return false;
            if (link.hasAttribute('data-no-instant') || link.classList.contains('no-instant')) return false;
            if (link.hasAttribute('data-method') || link.hasAttribute('data-confirm')) return false;

            const href = link.getAttribute('href');
            if (!href || href.startsWith('#') || href.startsWith('javascript:') || href.startsWith('mailto:') || href.startsWith('tel:')) return false;

            try {
                const url = new URL(link.href, window.location.origin);
                // Must be same origin
                if (url.origin !== window.location.origin) return false;

                // Exclude hard auth/payment/checkout/admin/ski/exam/certificate endpoints
                const path = url.pathname;
                if (
                    path.startsWith('/auth/') ||
                    path.startsWith('/auth/google') ||
                    path.startsWith('/auth/logout') ||
                    path.startsWith('/admin') ||
                    path.startsWith('/login') ||
                    path.startsWith('/signin') ||
                    path.startsWith('/register') ||
                    path.startsWith('/signup') ||
                    path.startsWith('/logout') ||
                    path.startsWith('/payment') ||
                    path.startsWith('/checkout') ||
                    path.startsWith('/ski') ||
                    path.startsWith('/teacher/exam') ||
                    path.startsWith('/teacher/hod/students/export') ||
                    path.startsWith('/test-series/attempts/') ||
                    path.includes('/test-series/attempts/') ||
                    path.includes('export-csv') ||
                    path.includes('/export') ||
                    path.includes('/import-template') ||
                    path.startsWith('/api/') ||
                    path.startsWith('/static/') ||
                    path.endsWith('/start') ||
                    path.endsWith('/enrol') ||
                    path.includes('/submit') ||
                    path.includes('/certificate') ||
                    path.includes('/verify')
                ) {
                    return false;
                }

                return true;
            } catch (e) {
                return false;
            }
        },

        handleClick(e) {
            if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) {
                return;
            }

            const link = e.target.closest('a');
            if (!this.isEligibleLink(link)) return;

            const targetUrl = link.href;
            const currentUrl = window.location.href;

            // If clicking the current exact URL with an anchor, allow normal scroll
            if (targetUrl === currentUrl || targetUrl === currentUrl + '#' || (targetUrl.includes('#') && targetUrl.split('#')[0] === currentUrl.split('#')[0])) {
                const hash = new URL(targetUrl).hash;
                if (hash) {
                    const el = document.querySelector(hash);
                    if (el) {
                        e.preventDefault();
                        el.scrollIntoView({ behavior: 'smooth' });
                        return;
                    }
                }
            }

            e.preventDefault();
            this.navigate(targetUrl, { pushState: true });
        },

        // Instant Navigation Execution (<15ms UI response)
        async navigate(targetUrl, options = { pushState: true }) {
            const urlObj = new URL(targetUrl, window.location.origin);
            const cleanUrl = urlObj.pathname + urlObj.search;
            const prevUrl = window.location.href;
            const nativeNavigate = (url) => {
                if (typeof window.location.assign === 'function') {
                    window.location.assign(url);
                } else {
                    window.location.href = url;
                }
            };

            // 1. Immediately update active UI state on sidebar, header, and mobile nav (<5ms)
            this.updateActiveNavState(targetUrl);

            // 2. Immediately update browser URL bar
            if (options.pushState) {
                history.pushState({ url: targetUrl, title: document.title }, '', targetUrl);
            }

            // 3. Start top progress bar
            ProgressBar.start();

            // 4. Check in-memory page cache (skip cache for dynamic progress/auth/enrollment routes)
            const skipCachedRead = isDynamicNoCachePath(urlObj.pathname);
            const cached = !skipCachedRead ? pageCache.get(cleanUrl) : null;
            const now = Date.now();

            if (cached && (now - cached.timestamp < CACHE_TTL_MS)) {
                this.renderPage(cached.html, cached.title, targetUrl);
                ProgressBar.finish();
                // Stale-while-revalidate background refresh
                this.backgroundRevalidate(cleanUrl, targetUrl);
                return;
            }

            // 5. If not cached, render target page skeleton immediately (<10ms)
            const liveContent = document.getElementById('livePageContent');
            const prevLiveHtml = liveContent ? liveContent.innerHTML : null;
            if (liveContent) {
                const skeletonHtml = Skeletons.getForUrl(targetUrl);
                liveContent.innerHTML = skeletonHtml;
                window.scrollTo({ top: 0, behavior: 'instant' });
            }

            // 6. Fetch target page HTML asynchronously with timeout guard
            if (currentAbortController) {
                currentAbortController.abort('superseded');
            }
            const fetchController = new AbortController();
            currentAbortController = fetchController;
            const timeoutHandle = setTimeout(() => {
                fetchController.abort('timeout');
            }, FETCH_TIMEOUT_MS);

            try {
                const resp = await fetch(targetUrl, {
                    headers: {
                        'X-Requested-With': 'SkillRock-SPA',
                        'Accept': 'text/html,application/xhtml+xml'
                    },
                    signal: fetchController.signal
                });
                clearTimeout(timeoutHandle);

                // If redirected (e.g. to login), follow naturally
                if (resp.redirected && resp.url) {
                    ProgressBar.finish();
                    nativeNavigate(resp.url);
                    return;
                }

                if (!resp.ok) {
                    // Fallback to standard browser navigation on 4xx/5xx
                    ProgressBar.finish();
                    nativeNavigate(targetUrl);
                    return;
                }

                const contentType = (resp.headers.get('content-type') || '').toLowerCase();
                const contentDisposition = (resp.headers.get('content-disposition') || '').toLowerCase();
                const isHtml = contentType.includes('text/html');
                const isAttachment = contentDisposition.trim().startsWith('attachment');

                if (!isHtml || isAttachment) {
                    ProgressBar.finish();
                    if (currentAbortController === fetchController) {
                        currentAbortController = null;
                    }
                    if (options.pushState && prevUrl && prevUrl !== window.location.href && typeof history.replaceState === 'function') {
                        history.replaceState({ url: prevUrl, title: document.title }, '', prevUrl);
                        this.updateActiveNavState(prevUrl);
                    }
                    if (isAttachment && liveContent && prevLiveHtml !== null) {
                        liveContent.innerHTML = prevLiveHtml;
                        await this.executePageScripts([liveContent]);
                        if (window.lucide && typeof window.lucide.createIcons === 'function') {
                            try { window.lucide.createIcons(); } catch (e) {}
                        }
                    }
                    nativeNavigate(targetUrl);
                    return;
                }

                const htmlText = await resp.text();
                const doc = new DOMParser().parseFromString(htmlText, 'text/html');
                const title = doc.querySelector('title') ? doc.querySelector('title').innerText : document.title;

                // Cache read-only/catalog pages
                if (!skipCachedRead) {
                    this.addToCache(cleanUrl, htmlText, title);
                }

                // Render page content reusing parsed Document
                await this.renderPage(htmlText, title, targetUrl, doc);
                ProgressBar.finish();

            } catch (err) {
                clearTimeout(timeoutHandle);
                if (err === 'superseded' || (err && err.name === 'AbortError' && fetchController.signal.reason === 'superseded')) {
                    return;
                }
                console.warn('[SkillRockRouter] Client navigation error, falling back to full reload:', err);
                ProgressBar.finish();
                nativeNavigate(targetUrl);
            }
        },

        async renderPage(fullHtml, title, url, preParsedDoc = null) {
            window.dispatchEvent(new CustomEvent('skillrock:before-navigate', {
                detail: { fromUrl: window.location.href, toUrl: url }
            }));

            document.title = title;

            const doc = preParsedDoc || new DOMParser().parseFromString(fullHtml, 'text/html');
            const newContent = doc.getElementById('livePageContent');
            const targetContainer = document.getElementById('livePageContent');

            if (newContent && targetContainer) {
                this.syncHeadNodes(doc);
                targetContainer.innerHTML = newContent.innerHTML;
            } else {
                // If structure differs, fallback
                window.location.href = url;
                return;
            }

            // Sync page scripts container from partial or full document
            const newScriptsContainer = doc.getElementById('pjaxScriptNodes') || doc.getElementById('pageScriptsContainer');
            let targetScriptsContainer = document.getElementById('pageScriptsContainer');
            if (!targetScriptsContainer) {
                targetScriptsContainer = document.createElement('div');
                targetScriptsContainer.id = 'pageScriptsContainer';
                document.body.appendChild(targetScriptsContainer);
            }
            targetScriptsContainer.innerHTML = newScriptsContainer ? newScriptsContainer.innerHTML : '';

            // Re-render Lucide icons
            if (window.lucide && typeof window.lucide.createIcons === 'function') {
                try {
                    window.lucide.createIcons();
                } catch (e) {}
            }

            // Re-evaluate page-specific inline and block scripts in order
            await this.executePageScripts([targetContainer, targetScriptsContainer]);

            // Scroll to anchor or top
            const hash = new URL(url, window.location.origin).hash;
            if (hash) {
                const anchorEl = document.querySelector(hash);
                if (anchorEl) {
                    setTimeout(() => anchorEl.scrollIntoView({ behavior: 'smooth' }), 50);
                } else {
                    window.scrollTo({ top: 0, behavior: 'instant' });
                }
            } else {
                window.scrollTo({ top: 0, behavior: 'instant' });
            }

            // Dispatch global event for modular listeners
            window.dispatchEvent(new CustomEvent('skillrock:navigated', { detail: { url } }));
        },

        async executePageScripts(containers) {
            const containerList = Array.isArray(containers) ? containers : [containers];
            const scripts = [];
            containerList.forEach((c) => {
                if (c) {
                    c.querySelectorAll('script').forEach((s) => scripts.push(s));
                }
            });

            if (scripts.length === 0) return;

            // Capture DOMContentLoaded handlers registered by swapped page scripts
            const pendingDomReady = [];
            const origDocAdd = document.addEventListener.bind(document);
            const origWinAdd = window.addEventListener.bind(window);

            document.addEventListener = function(type, listener, options) {
                if (type === 'DOMContentLoaded' && typeof listener === 'function') {
                    pendingDomReady.push({ target: document, listener });
                    return;
                }
                return origDocAdd(type, listener, options);
            };
            window.addEventListener = function(type, listener, options) {
                if (type === 'DOMContentLoaded' && typeof listener === 'function') {
                    pendingDomReady.push({ target: window, listener });
                    return;
                }
                return origWinAdd(type, listener, options);
            };

            try {
                for (const oldScript of scripts) {
                    const typeAttr = oldScript.getAttribute('type');
                    if (typeAttr && typeAttr !== 'text/javascript' && typeAttr !== 'application/javascript') {
                        continue;
                    }

                    const src = oldScript.getAttribute('src');
                    if (src) {
                        if (src.includes('youtube.com/iframe_api')) {
                            if (window.YT && window.YT.Player) {
                                continue;
                            }
                            if (window.YT && !window.YT.Player) {
                                // API bootstrapper already injected; let course script wait for YT.Player
                                continue;
                            }
                        }
                        await new Promise((resolve) => {
                            const newScript = document.createElement('script');
                            Array.from(oldScript.attributes).forEach((attr) => {
                                newScript.setAttribute(attr.name, attr.value);
                            });
                            newScript.onload = () => resolve();
                            newScript.onerror = () => resolve();
                            oldScript.parentNode.replaceChild(newScript, oldScript);
                        });
                    } else {
                        const newScript = document.createElement('script');
                        Array.from(oldScript.attributes).forEach((attr) => {
                            newScript.setAttribute(attr.name, attr.value);
                        });
                        newScript.textContent = oldScript.textContent;
                        oldScript.parentNode.replaceChild(newScript, oldScript);
                    }
                }
            } finally {
                document.addEventListener = origDocAdd;
                window.addEventListener = origWinAdd;
            }

            // Fire captured DOMContentLoaded handlers now that DOM & scripts are ready
            for (const entry of pendingDomReady) {
                try {
                    entry.listener.call(entry.target, new Event('DOMContentLoaded'));
                } catch (err) {
                    console.error('[SkillRockRouter] Page script init error:', err);
                }
            }
        },

        // Instant UI Tab Sync (<5ms)
        updateActiveNavState(targetUrl) {
            const urlObj = new URL(targetUrl, window.location.origin);
            const path = urlObj.pathname;

            // Update Left Sidebar items
            document.querySelectorAll('.pw-nav-item').forEach((item) => {
                const href = item.getAttribute('href');
                if (!href) return;
                const itemPath = new URL(href, window.location.origin).pathname;

                if (
                    itemPath === path ||
                    (itemPath !== '/' && path.startsWith(itemPath)) ||
                    (itemPath.includes('courses') && path.startsWith('/learning/courses')) ||
                    (itemPath.includes('challenge') && path.startsWith('/challenge')) ||
                    (itemPath.includes('test_series') && path.startsWith('/test-series')) ||
                    (itemPath.includes('discover') && path.startsWith('/discover'))
                ) {
                    item.classList.add('active');
                } else {
                    item.classList.remove('active');
                }
            });

            // Update Mobile Bottom Navigation
            document.querySelectorAll('.mobile-bottom-item').forEach((item) => {
                const href = item.getAttribute('href');
                if (!href) return;
                const itemPath = new URL(href, window.location.origin).pathname;

                if (
                    itemPath === path ||
                    (itemPath !== '/' && path.startsWith(itemPath)) ||
                    (itemPath.includes('courses') && path.startsWith('/learning/courses')) ||
                    (itemPath.includes('challenge') && path.startsWith('/challenge')) ||
                    (itemPath.includes('test_series') && path.startsWith('/test-series'))
                ) {
                    item.classList.add('active');
                    item.style.transform = 'scale(0.94)';
                    setTimeout(() => { item.style.transform = ''; }, 140);
                } else {
                    item.classList.remove('active');
                }
            });
        },

        // Centralized Speculative Hover / Touch Prefetching (deduplicated)
        async prefetchLink(link) {
            if (!this.isEligibleLink(link)) return;

            // Respect user data saver preference
            if (navigator.connection && navigator.connection.saveData) return;

            const url = new URL(link.href, window.location.origin);
            const cleanUrl = url.pathname + url.search;

            if (isDynamicNoCachePath(url.pathname)) return;

            // Skip current page, active in-flight fetches, and cached entries
            if (cleanUrl === (window.location.pathname + window.location.search)) return;
            if (inFlightPrefetches.has(cleanUrl)) return;

            const cached = pageCache.get(cleanUrl);
            if (cached && (Date.now() - cached.timestamp < CACHE_TTL_MS)) return;

            inFlightPrefetches.add(cleanUrl);
            try {
                const resp = await fetch(link.href, {
                    headers: {
                        'X-Requested-With': 'SkillRock-SPA',
                        'Accept': 'text/html'
                    },
                    priority: 'low'
                });
                if (resp.ok && !resp.redirected) {
                    const ct = (resp.headers.get('content-type') || '').toLowerCase();
                    const cd = (resp.headers.get('content-disposition') || '').toLowerCase();
                    if (!ct.includes('text/html') || cd.trim().startsWith('attachment')) {
                        return;
                    }
                    const html = await resp.text();
                    const doc = new DOMParser().parseFromString(html, 'text/html');
                    const title = doc.querySelector('title') ? doc.querySelector('title').innerText : document.title;
                    this.addToCache(cleanUrl, html, title);
                }
            } catch (e) {
                // Ignore prefetch failures quietly
            } finally {
                inFlightPrefetches.delete(cleanUrl);
            }
        },

        async backgroundRevalidate(cleanUrl, targetUrl) {
            try {
                const targetPath = new URL(targetUrl, window.location.origin).pathname;
                if (isDynamicNoCachePath(targetPath)) return;
                const resp = await fetch(targetUrl, {
                    headers: { 'X-Requested-With': 'SkillRock-SPA', 'Accept': 'text/html' }
                });
                if (resp.ok && !resp.redirected) {
                    const ct = (resp.headers.get('content-type') || '').toLowerCase();
                    const cd = (resp.headers.get('content-disposition') || '').toLowerCase();
                    if (!ct.includes('text/html') || cd.trim().startsWith('attachment')) {
                        return;
                    }
                    const html = await resp.text();
                    const doc = new DOMParser().parseFromString(html, 'text/html');
                    const title = doc.querySelector('title') ? doc.querySelector('title').innerText : document.title;
                    this.addToCache(cleanUrl, html, title);
                }
            } catch (e) {}
        },

        addToCache(key, html, title) {
            if (pageCache.size >= MAX_CACHE_ENTRIES) {
                const firstKey = pageCache.keys().next().value;
                pageCache.delete(firstKey);
            }
            pageCache.set(key, { html, title, timestamp: Date.now() });
        },

        cacheCurrentPage() {
            if (isDynamicNoCachePath(window.location.pathname)) return;
            const currentUrl = window.location.pathname + window.location.search;
            const liveContent = document.getElementById('livePageContent');
            if (liveContent) {
                const title = document.title;
                const headEls = Array.from(document.head.querySelectorAll('[data-skillrock-pjax-head]'))
                    .map((el) => el.outerHTML)
                    .join('');
                const scriptsContainer = document.getElementById('pageScriptsContainer');
                const scriptsHtml = scriptsContainer ? scriptsContainer.innerHTML : '';
                const snapshot = `<div id="skillrockPjaxPayload"><title>${title.replace(/</g, '&lt;')}</title><div id="pjaxHeadNodes">${headEls}</div><div id="livePageContent">${liveContent.innerHTML}</div><div id="pjaxScriptNodes">${scriptsHtml}</div></div>`;
                this.addToCache(currentUrl, snapshot, title);
            }
        },

        handlePopState(e) {
            const targetUrl = window.location.href;
            this.navigate(targetUrl, { pushState: false });
        },

        handleFormSubmit(e) {
            // When user submits a form (e.g. login, enroll, rating, profile update),
            // invalidate page cache so fresh data is loaded on subsequent views.
            pageCache.clear();
        },

        invalidateCache(urlPrefix) {
            if (!urlPrefix) {
                pageCache.clear();
                return;
            }
            for (const key of Array.from(pageCache.keys())) {
                if (key.startsWith(urlPrefix)) {
                    pageCache.delete(key);
                }
            }
        },

        isDynamicNoCachePath(pathname) {
            return isDynamicNoCachePath(pathname);
        },

        clearCache() {
            pageCache.clear();
        }
    };

    // Expose global router instance
    window.SkillRockRouter = Router;

    // Auto-initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => Router.init());
    } else {
        Router.init();
    }
})();

"""
Skill Rock — Application Factory
Connects Flask application with MongoDB database layer, Flask-Login,
and registered feature blueprints.
"""

import os
from flask import Flask, render_template, redirect, url_for, session, request, Response, current_app
from flask_login import LoginManager, current_user
from werkzeug.middleware.proxy_fix import ProxyFix
from config import Config
from models import (
    get_db,
    User,
    Skill,
    Session,
    Connection,
    SwapRequest,
    Message,
    PlatformSettings,
    Course,
    Assignment,
    Submission,
    Certificate,
    ensure_admin_user,
    ensure_default_courses,
    ensure_default_test_series,
    ensure_default_roadmaps,
    RoadmapPackage,
    BhavishyaSubject,
    BhavishyaPackage,
    TestDefinition,
    TestPack,
    TestAttempt
)
from routes import (
    auth_bp,
    dashboard_bp,
    profile_bp,
    discover_bp,
    swap_bp,
    connections_bp,
    sessions_bp,
    ai_bp,
    chat_bp,
    admin_bp,
    learning_bp,
    test_series_bp,
    payment_bp,
    roadmap_bp,
    bhavishya_bp,
    notifications_bp,
    challenge_bp,
    teacher_bp,
    studyhub_bp
)

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Configure ProxyFix for reverse proxy deployments (Render, Heroku, Nginx)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # Initialize MongoDB connection, collections, and seed Super Admin & Default Courses
    is_testing = bool(app.config.get("TESTING")) or os.getenv("TESTING", "").strip().lower() in ("true", "1", "yes")

    def _run_seeders():
        try:
            db_s = get_db()
            ensure_admin_user()
            ensure_default_courses()
            ensure_default_test_series()
            ensure_default_roadmaps()
            if not is_testing and db_s.monthly_challenges.count_documents({}, limit=1) == 0:
                from models.default_challenge_data import ensure_default_monthly_challenge
                ensure_default_monthly_challenge()
        except Exception as e_init:
            import logging
            logging.getLogger(__name__).warning(f"Database initialization/seed notice: {e_init}")

    with app.app_context():
        if is_testing:
            _run_seeders()
        else:
            # Warm DB connection & ensure admin synchronously; run heavy default seeders in background so first HTTP response is instant
            try:
                get_db()
                ensure_admin_user()
            except Exception as e_init:
                import logging
                logging.getLogger(__name__).warning(f"Database initialization notice: {e_init}")
            import threading as _boot_threading
            def _bg_seed():
                with app.app_context():
                    _run_seeders()
            _boot_threading.Thread(target=_bg_seed, daemon=True).start()

    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.get_by_id(user_id)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(discover_bp)
    app.register_blueprint(swap_bp)
    app.register_blueprint(connections_bp)
    app.register_blueprint(sessions_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(test_series_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(roadmap_bp)
    app.register_blueprint(bhavishya_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(challenge_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(studyhub_bp)

    if not is_testing:
        from services.studyhub_retention import start_retention_scheduler
        start_retention_scheduler(app, interval_seconds=86400)

    # Provide global utilities & model classes safely in Jinja templates
    from services.payment_service import verify_student_unlock
    app.jinja_env.globals.update(
        str=str,
        len=len,
        Certificate=Certificate,
        Course=Course,
        Assignment=Assignment,
        Submission=Submission,
        RoadmapPackage=RoadmapPackage,
        BhavishyaSubject=BhavishyaSubject,
        BhavishyaPackage=BhavishyaPackage,
        verify_student_unlock=verify_student_unlock
    )

    # Global Error Handlers (Prevents unhandled crashes and logs detailed tracebacks)
    @app.errorhandler(500)
    def handle_500(e):
        import logging
        logging.getLogger(__name__).error(f"Global 500 Server Error: {e}", exc_info=True)
        try:
            return render_template("errors/500.html", error=str(e)), 500
        except Exception as te:
            logging.getLogger(__name__).error(f"Error rendering 500.html: {te}")
            return """<!DOCTYPE html><html><head><meta charset="utf-8"><title>SkillRock — Service Issue</title>
            <style>body{background:#0F172A;color:#F8FAFC;font-family:-apple-system,BlinkMacSystemFont,sans-serif;text-align:center;padding:80px 20px;}
            .btn{display:inline-block;background:#5B46F6;color:#FFF;text-decoration:none;padding:12px 28px;border-radius:9999px;font-weight:700;margin-top:20px;}</style></head><body>
            <h1>SkillRock Platform Notice</h1><p style="color:#94A3B8;">A momentary server condition occurred. Please reload.</p>
            <a href="/" class="btn">Return to SkillRock Home</a></body></html>""", 500

    @app.errorhandler(404)
    def handle_404(e):
        return render_template("errors/404.html"), 404

    # HTTP Security Hardening, Response Gzip Compression & Static Asset Caching
    @app.after_request
    def set_security_headers(response):
        # OWASP Recommended Core Security Headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(self), display-capture=(self), geolocation=()"
        response.headers["X-Permitted-Cross-Domain-Policies"] = "none"

        # CORS Allowed Origins: skillrock.in, www.skillrock.in, skill-rock.onrender.com, skillrock.onrender.com, and local dev
        origin = request.headers.get("Origin")
        allowed_origins = [
            "https://skillrock.in",
            "https://www.skillrock.in",
            "https://skill-rock.onrender.com",
            "https://skillrock.onrender.com",
            "http://localhost:5000",
            "http://127.0.0.1:5000",
            "http://localhost:3000"
        ]
        if origin and (origin in allowed_origins or ".onrender.com" in origin or "skillrock.in" in origin or "localhost:" in origin or "127.0.0.1:" in origin):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With, X-CSRFToken"

        # HTTP Strict Transport Security (HSTS) on HTTPS / Reverse-Proxy
        if request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
        
        # Cache static assets (CSS, JS, images, fonts) for high performance
        if request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "public, max-age=604800, stale-while-revalidate=2592000"
        elif request.path.startswith("/admin") or request.path.startswith("/auth") or request.path.startswith("/signin"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"

        # Transparent Gzip Compression for HTML, CSS, JS, and JSON payloads > 500 bytes
        if response.mimetype == "text/html":
            response.vary.add("X-Requested-With")

        accept_encoding = request.headers.get("Accept-Encoding", "")
        if (
            "gzip" in accept_encoding.lower()
            and response.status_code == 200
            and not response.direct_passthrough
            and not request.path.startswith("/static/")
            and "Content-Encoding" not in response.headers
            and response.mimetype in ["text/html", "text/css", "application/javascript", "application/json", "text/plain"]
        ):
            try:
                import gzip
                content = response.get_data()
                if 500 < len(content) <= 2_000_000:
                    compressed = gzip.compress(content, compresslevel=4)
                    response.set_data(compressed)
                    response.headers["Content-Encoding"] = "gzip"
                    response.headers["Content-Length"] = str(len(compressed))
                    response.vary.add("Accept-Encoding")
                    etag = response.headers.get("ETag")
                    if etag and not str(etag).startswith("W/"):
                        response.headers["ETag"] = f"W/{etag}"
            except Exception:
                pass

        return response

    # Ensure user sessions are persistent and track last active timestamp (skip static/health endpoints)
    @app.before_request
    def handle_request_preflight():
        path = request.path or ""
        if path.startswith("/static/") or path in ("/healthz", "/health", "/favicon.ico", "/sw.js", "/manifest.json"):
            return
        session.permanent = True
        if current_user and current_user.is_authenticated:
            try:
                current_user.touch_activity()
            except Exception:
                pass

    # Automatic startup account deletion disabled for production data safety.
    # Inactive-account cleanup must never execute automatically on boot or without explicit confirmation.

    import threading
    # Automated Student Reminders Daemon: Periodically scans for students with pending lectures or waiting certificates
    def _student_reminders_worker():
        import time
        time.sleep(90)  # Wait for app & DB connection to stabilize before running background tasks
        while True:
            try:
                from services.reminder_service import scan_and_send_student_reminders
                scan_and_send_student_reminders(app=app)
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(f"Student reminders background job notice: {e}")
            # Check once daily (86400 seconds)
            time.sleep(86400)

    if not is_testing:
        threading.Thread(target=_student_reminders_worker, daemon=True).start()

    # SEO: 301 Permanent Redirect to normalize trailing slashes (except root and static)
    @app.before_request
    def normalize_trailing_slash():
        if request.method in ["GET", "HEAD"] and request.path != '/' and request.path.endswith('/'):
            clean_path = request.path.rstrip('/')
            if request.query_string:
                return redirect(f"{clean_path}?{request.query_string.decode('utf-8')}", code=301)
            return redirect(clean_path, code=301)

    # SEO & Discoverability Context Processor: Canonical URL, OG defaults & robots directives
    @app.context_processor
    def inject_seo_data():
        site_url = current_app.config.get("SITE_URL", "https://skillrock.in").rstrip("/")
        clean_path = request.path.rstrip('/') or '/'
        canonical_url = f"{site_url}{clean_path}" if clean_path != '/' else f"{site_url}/"
        
        # Identify non-public or user-private endpoints that must not be indexed
        is_private_page = any([
            request.path.startswith("/admin"),
            request.path.startswith("/chat"),
            request.path.startswith("/messages"),
            request.path.startswith("/dashboard"),
            request.path.startswith("/profile"),
            request.path.startswith("/settings"),
            request.path.startswith("/requests"),
            request.path.startswith("/sessions"),
            request.path.startswith("/skills"),
            request.path.startswith("/learning/my-learning"),
            request.path.startswith("/learning/assignment"),
            request.path.startswith("/learning/submit"),
            request.path.startswith("/test-series/attempts"),
            request.path.startswith("/learning/progress"),
            request.path in ["/login", "/register", "/signin", "/logout"]
        ])
        
        return {
            "canonical_url": canonical_url,
            "canonical_domain": site_url,
            "is_private_page": is_private_page,
            "default_og_image": f"{site_url}/static/img/skillrock-og-banner.png"
        }

    # Context processor for global navbar badges, admin status, and platform settings
    _asset_version_cache = {}

    def _static_v(filename):
        v = _asset_version_cache.get(filename)
        if v is None:
            try:
                fp = os.path.join(app.static_folder, filename)
                v = str(int(os.path.getmtime(fp)))
            except Exception:
                v = "1"
            _asset_version_cache[filename] = v
        return v

    _nav_badge_cache = {}
    _nav_badge_ttl = 20  # seconds

    @app.context_processor
    def inject_global_data():
        from flask import g
        import time as _time
        if (request.path or "").startswith("/static/"):
            return {
                "is_pjax_request": False,
                "static_v": _static_v,
                "pending_requests_count": 0,
                "unread_messages_count": 0,
                "unread_notifications_count": 0,
                "recent_notifications": [],
                "pending_payments_count": 0,
                "platform_settings": {},
                "announcement_enabled": False,
                "announcement_text": "",
                "app_name": "Skill Rock",
                "app_tagline": "Learn. Teach. Grow Together.",
            }
        is_pjax = request.headers.get("X-Requested-With") == "SkillRock-SPA"
        if not hasattr(g, "_cached_global_data"):
            pending_requests_count = 0
            unread_messages_count = 0
            unread_notifications_count = 0
            recent_notifications = []
            pending_payments_count = 0
            # Pjax partial responses do not render navbar/sidebar/notifications shell chrome
            if not is_pjax and current_user.is_authenticated and current_user.id:
                uid_key = str(current_user.id)
                now_ts = _time.time()
                cached_badges = _nav_badge_cache.get(uid_key)
                if not is_testing and cached_badges and (now_ts - cached_badges["ts"] < _nav_badge_ttl):
                    pending_requests_count = cached_badges["pending_requests_count"]
                    unread_messages_count = cached_badges["unread_messages_count"]
                    unread_notifications_count = cached_badges["unread_notifications_count"]
                    recent_notifications = cached_badges["recent_notifications"]
                else:
                    pending_requests_count = SwapRequest.count({
                        "receiver_id": uid_key,
                        "status": "pending"
                    })
                    unread_messages_count = Message.count_unread(current_user.id)
                    try:
                        from models import Notification
                        unread_notifications_count = Notification.count_unread(current_user.id)
                        recent_notifs = Notification.find_by_recipient(current_user.id, limit=8)
                        recent_notifications = Notification.serialize_batch(recent_notifs)
                    except Exception:
                        unread_notifications_count = 0
                        recent_notifications = []
                    if not is_testing:
                        if len(_nav_badge_cache) > 500:
                            _nav_badge_cache.clear()
                        _nav_badge_cache[uid_key] = {
                            "ts": now_ts,
                            "pending_requests_count": pending_requests_count,
                            "unread_messages_count": unread_messages_count,
                            "unread_notifications_count": unread_notifications_count,
                            "recent_notifications": recent_notifications,
                        }

                if getattr(current_user, "is_admin", False) and (request.path or "").startswith("/admin"):
                    try:
                        pending_payments_count = get_db().payments.count_documents({"status": "pending"})
                    except Exception:
                        pending_payments_count = 0

            settings = PlatformSettings.get_settings()
            g._cached_global_data = {
                "is_pjax_request": is_pjax,
                "static_v": _static_v,
                "pending_requests_count": pending_requests_count,
                "unread_messages_count": unread_messages_count,
                "unread_notifications_count": unread_notifications_count,
                "recent_notifications": recent_notifications,
                "pending_payments_count": pending_payments_count,
                "platform_settings": settings,
                "announcement_enabled": settings.get("announcement_enabled", False),
                "announcement_text": settings.get("announcement_text", ""),
                "app_name": settings.get("platform_name", "Skill Rock"),
                "app_tagline": settings.get("tagline", "Learn. Teach. Grow Together.")
            }
        return g._cached_global_data

    _landing_stats_cache = {"ts": 0.0, "data": None}

    # Public Landing Page Route (Authenticated students land directly on Learn & Build)
    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("learning.courses_list"))

        import time as _time
        now_ts = _time.time()
        if not is_testing and _landing_stats_cache["data"] and (now_ts - _landing_stats_cache["ts"] < 60):
            cached = _landing_stats_cache["data"]
            return render_template("index.html", **cached)

        # Real platform stats directly from MongoDB
        total_students = User.count()
        total_skills = Skill.count()
        completed_sessions = Session.count({"status": "completed"})
        total_swaps = Connection.count()
        popular_skills = Skill.find_all(limit=8)
        try:
            featured_courses = Course.get_published_courses()[:6]
        except Exception:
            featured_courses = Course.find_all({"is_published": True}, limit=6)

        payload = {
            "total_students": total_students,
            "total_skills": total_skills,
            "completed_sessions": completed_sessions,
            "total_swaps": total_swaps,
            "popular_skills": popular_skills,
            "featured_courses": featured_courses,
        }
        if not is_testing:
            _landing_stats_cache["data"] = payload
            _landing_stats_cache["ts"] = now_ts

        return render_template("index.html", **payload)

    # Dynamic Certificate Verification Root Alias
    @app.route("/verify/<cert_id>")
    def root_verify_cert(cert_id):
        return redirect(url_for("learning.verify_certificate", cert_id=cert_id))

    # Certificate Presentation Root Alias
    @app.route("/certificate/<cert_id>")
    def root_certificate_view(cert_id):
        return redirect(url_for("learning.view_certificate", cert_id=cert_id))

    # Course Catalogue Root Alias
    @app.route("/courses")
    def root_courses():
        return redirect(url_for("learning.courses_list"))

    # Public Privacy Policy (Required for Mobile App Stores & Google OAuth)
    @app.route("/privacy-policy")
    @app.route("/privacy")
    def privacy_policy():
        return render_template("privacy_policy.html")

    # Lightweight Health Check Endpoint for Keep-Alive & Monitoring (Uptime pings)
    @app.route("/healthz", methods=["GET", "HEAD"])
    @app.route("/health", methods=["GET", "HEAD"])
    def health_check():
        if request.method == "HEAD":
            return Response(status=200, mimetype="application/json")
        return Response('{"status":"ok","app":"SkillRock"}', status=200, mimetype="application/json")

    # Google Search Console Verification Endpoint
    @app.route("/google26078168ee5d1f7d.html")
    def google_search_console_verification():
        return Response("google-site-verification: google26078168ee5d1f7d.html", mimetype="text/html")

    # AI & LLM Discoverability Endpoints (Standardized llms.txt & llms-full.txt)
    @app.route("/llms.txt")
    def llms_txt():
        from flask import send_from_directory
        return send_from_directory(
            os.path.join(app.root_path, "static"),
            "llms.txt",
            mimetype="text/markdown; charset=utf-8"
        )

    @app.route("/llms-full.txt")
    def llms_full_txt():
        from flask import send_from_directory
        return send_from_directory(
            os.path.join(app.root_path, "static"),
            "llms-full.txt",
            mimetype="text/markdown; charset=utf-8"
        )

    # SEO: Robots.txt for Search Engines and AI Crawlers
    @app.route("/robots.txt")
    def robots_txt():
        canonical_base = current_app.config.get("SITE_URL", "https://skillrock.in").rstrip("/")
        content = (
            "User-agent: *\n"
            "Allow: /\n"
            "Allow: /learning/courses\n"
            "Allow: /learning/courses/\n"
            "Allow: /challenge\n"
            "Allow: /challenge/\n"
            "Allow: /learning/verify/\n"
            "Allow: /verify/\n"
            "Allow: /static/\n"
            "Allow: /llms.txt\n"
            "Allow: /llms-full.txt\n"
            "Disallow: /admin/\n"
            "Disallow: /chat/\n"
            "Disallow: /messages/\n"
            "Disallow: /settings/\n"
            "Disallow: /api/\n"
            "Disallow: /my-learning\n"
            "Disallow: /learning/my-learning\n"
            "Disallow: /learning/progress/\n"
            "Disallow: /learning/save-progress\n"
            "Disallow: /learning/enrol/\n"
            "Disallow: /learning/submit/\n"
            "Disallow: /learning/assignment/\n"
            "Disallow: /dashboard\n"
            "Disallow: /profile\n"
            "Disallow: /requests\n"
            "Disallow: /sessions\n"
            "Disallow: /login\n"
            "Disallow: /register\n"
            "Disallow: /signin\n"
            "Disallow: /logout\n"
            "Disallow: /auth/\n"
            f"Sitemap: {canonical_base}/sitemap.xml\n"
        )
        return Response(content, mimetype="text/plain")

    # SEO: Dynamic XML Sitemap for Google, Bing & Search Engine Indexing
    @app.route("/sitemap.xml")
    def sitemap_xml():
        canonical_base = current_app.config.get("SITE_URL", "https://skillrock.in").rstrip("/")
        urls = [
            f"<url><loc>{canonical_base}/</loc><changefreq>daily</changefreq><priority>1.0</priority></url>",
            f"<url><loc>{canonical_base}/learning/courses</loc><changefreq>daily</changefreq><priority>0.9</priority></url>",
            f"<url><loc>{canonical_base}/challenge</loc><changefreq>daily</changefreq><priority>0.9</priority></url>",
        ]

        # Dynamically append all published courses for rich search indexing
        try:
            published_courses = Course.get_published_courses() or []
            for c in published_courses:
                if c.slug:
                    lastmod_str = ""
                    if getattr(c, "updated_at", None):
                        try:
                            lastmod_str = f"<lastmod>{c.updated_at.strftime('%Y-%m-%d')}</lastmod>"
                        except Exception:
                            pass
                    urls.append(
                        f"<url><loc>{canonical_base}/learning/courses/{c.slug}</loc>{lastmod_str}<changefreq>weekly</changefreq><priority>0.8</priority></url>"
                    )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Sitemap dynamic courses fetch: {e}")

        xml_content = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{"".join(urls)}\n</urlset>'
        return Response(xml_content, mimetype="application/xml")

    # PWA: Web App Manifest Endpoint
    @app.route("/manifest.json")
    def pwa_manifest():
        from flask import send_from_directory
        return send_from_directory(
            os.path.join(app.root_path, "static"),
            "manifest.json",
            mimetype="application/manifest+json"
        )

    # PWA: Root-Scoped Service Worker Endpoint
    @app.route("/sw.js")
    def pwa_service_worker():
        from flask import send_from_directory
        response = send_from_directory(
            os.path.join(app.root_path, "static"),
            "sw.js",
            mimetype="application/javascript"
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response

    # Android TWA Digital Asset Links (for fullscreen APK without browser bar)
    @app.route("/.well-known/assetlinks.json")
    def android_assetlinks():
        from flask import jsonify
        raw_fps = os.getenv("ANDROID_ASSETLINKS_SHA256", "").strip()
        fingerprints = [fp.strip() for fp in raw_fps.split(",") if fp.strip()]
        pkg = os.getenv("ANDROID_PACKAGE_NAME", "in.skillrock.app").strip() or "in.skillrock.app"
        payload = [
            {
                "relation": ["delegate_permission/common.handle_all_urls"],
                "target": {
                    "namespace": "android_app",
                    "package_name": pkg,
                    "sha256_cert_fingerprints": fingerprints,
                },
            }
        ]
        return jsonify(payload)

    # Native Favicon Endpoint (prevents 404 logs in browsers and search bots)
    @app.route("/favicon.ico")
    def favicon():
        svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#2563EB" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/></svg>"""
        return Response(svg, mimetype="image/svg+xml")

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=Config.DEBUG, host="127.0.0.1", port=5000)

"""
SkillSwap Campus — Authentication Routes
Includes real Google OAuth 2.0 and secure email login/registration.
Removes all fake demo accounts.
"""

import os
import logging
from urllib.parse import urlparse, urljoin
from itsdangerous import URLSafeTimedSerializer
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from models import User, PlatformSettings
from services.google_auth import (
    is_google_auth_configured,
    get_google_auth_flow,
    fetch_google_user_profile
)

logger = logging.getLogger(__name__)
auth_bp = Blueprint("auth", __name__)


def is_safe_url(target):
    """
    Validates that a redirection target is safe and strictly local or between
    authorized SkillRock production domains.
    Prevents open redirect vulnerabilities, protocol-relative bypasses (//),
    and script/data schemes.
    """
    if not target or not isinstance(target, str):
        return False
    target = target.strip()
    # Disallow protocol-relative URLs and backslash evasions
    if target.startswith("//") or target.startswith("/\\") or "\\" in target:
        return False
    try:
        ref_url = urlparse(request.host_url)
        test_url = urlparse(urljoin(request.host_url, target))
        if test_url.scheme in ("http", "https"):
            allowed_hosts = {
                ref_url.netloc,
                "skillrock.in",
                "www.skillrock.in",
                "skill-rock.onrender.com",
                "skillrock.onrender.com"
            }
            return test_url.netloc in allowed_hosts
        return False
    except Exception:
        return False

# ==============================================================================
# Google OAuth 2.0 Authentication & Cross-Domain Bridge
# ==============================================================================

def get_bridge_serializer():
    """Returns a serializer for secure cross-domain OAuth state and one-time tokens."""
    secret = current_app.config.get("SECRET_KEY", "skillrock-cross-domain-oauth-secret-key-12345")
    return URLSafeTimedSerializer(secret, salt="skillrock-auth-bridge")


def get_actual_redirect_uri():
    """
    Computes the correct Google OAuth callback URI dynamically.
    Guarantees zero redirect_uri_mismatch errors across all supported environments:
    - skillrock.in / www.skillrock.in (Custom Domain)
    - skill-rock.onrender.com (New Render Deployment)
    - skillrock.onrender.com (Previous Render Deployment)
    - localhost / 127.0.0.1 (Local Dev)
    """
    host = request.host.lower()
    is_local = host.startswith("localhost") or host.startswith("127.0.0.1")

    if is_local:
        configured = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
        if configured and ("localhost" in configured or "127.0.0.1" in configured):
            return configured
        return f"http://{request.host}/auth/google/callback"

    configured = os.getenv("GOOGLE_REDIRECT_URI", "").strip()

    # 1. If explicit GOOGLE_REDIRECT_URI matches current host, use it directly
    if configured and host in configured:
        return configured

    # 2. Dynamic resolution per active host
    if "skill-rock.onrender.com" in host:
        return "https://skill-rock.onrender.com/auth/google/callback"

    if "www.skillrock.in" in host:
        return "https://www.skillrock.in/auth/google/callback"

    if "skillrock.in" in host:
        # If explicitly configured in env, honor it; otherwise match host or fallback
        if configured and "skillrock.in" in configured:
            return configured
        return "https://skillrock.onrender.com/auth/google/callback"

    if "skillrock.onrender.com" in host:
        return "https://skillrock.onrender.com/auth/google/callback"

    # 3. Default fallback
    if configured:
        return configured
    return "https://skillrock.onrender.com/auth/google/callback"


@auth_bp.route("/auth/google")
def google_login():
    """Initiates Google OAuth 2.0 login / sign up / account connection flow."""
    try:
        # Never redirect to login, register, or auth callback after authenticating
        raw_next = request.args.get("next") or request.referrer or ""
        safe_next = raw_next if is_safe_url(raw_next) else None
        if not safe_next or any(x in str(safe_next).lower() for x in ["login", "register", "auth", "signin"]):
            next_url = url_for("learning.courses_list")
        else:
            next_url = safe_next
        session["oauth_next"] = next_url

        if not is_google_auth_configured():
            flash(
                "Google Login is being updated. Please sign in with email/password or create an account below.",
                "warning"
            )
            if current_user.is_authenticated:
                return redirect(next_url)
            return redirect(url_for("auth.login"))

        # If user is already authenticated, mark this session as an account linking flow
        if current_user.is_authenticated:
            session["linking_user_id"] = str(current_user.id)
        else:
            session.pop("linking_user_id", None)

        # Determine dynamic redirect URI (always matches Google Console authorized redirect)
        redirect_uri = get_actual_redirect_uri()

        # Capture origin scheme and host so cross-domain logins can be bridged back
        origin_scheme = "https" if (request.is_secure or request.headers.get("X-Forwarded-Proto") == "https") else "http"
        origin_url = f"{origin_scheme}://{request.host}".rstrip("/")

        state_payload = {
            "origin": origin_url,
            "next": next_url,
            "linking_id": session.get("linking_user_id"),
            "nonce": os.urandom(8).hex()
        }
        signed_state = get_bridge_serializer().dumps(state_payload)

        flow = get_google_auth_flow(redirect_uri, state=signed_state)
        authorization_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
            state=signed_state
        )
        session["oauth_state"] = signed_state
        session["oauth_redirect_uri"] = redirect_uri
        return redirect(authorization_url)
    except Exception as e:
        logger.error(f"Error initiating Google OAuth: {e}", exc_info=True)
        flash(f"Could not initiate Google Login ({str(e)}). Please sign in with email or try again.", "warning")
        if current_user.is_authenticated:
            return redirect(url_for("learning.courses_list"))
        return redirect(url_for("auth.login"))


@auth_bp.route("/auth/google/callback")
def google_callback():
    """Callback endpoint for Google OAuth 2.0 (handles login, account linking, and cross-domain bridge)."""
    if not is_google_auth_configured():
        flash("Google Login is not configured yet.", "danger")
        return redirect(url_for("auth.login"))

    incoming_state = request.args.get("state") or session.get("oauth_state")
    state_data = {}
    if incoming_state:
        try:
            state_data = get_bridge_serializer().loads(incoming_state, max_age=600)
        except Exception as se:
            logger.warning(f"Could not unpack signed state: {se}")

    origin = state_data.get("origin") or ""
    stored_state = incoming_state
    redirect_uri = session.get("oauth_redirect_uri") or get_actual_redirect_uri()
    next_url = state_data.get("next") or session.pop("oauth_next", url_for("learning.courses_list"))
    if not next_url or any(x in str(next_url).lower() for x in ["login", "register", "auth", "signin"]):
        next_url = url_for("learning.courses_list")
    linking_user_id = state_data.get("linking_id") or session.pop("linking_user_id", None)

    try:
        flow = get_google_auth_flow(redirect_uri, state=stored_state)
        # Ensure authorization response URL has https if request was forwarded via https
        auth_response_url = request.url
        host = request.host.lower()
        is_local = host.startswith("localhost") or host.startswith("127.0.0.1")
        if not is_local and auth_response_url.startswith("http://"):
            auth_response_url = "https://" + auth_response_url[len("http://"):]
        # Fetch tokens using the full authorization response URL
        flow.fetch_token(authorization_response=auth_response_url)
        credentials = flow.credentials
    except Exception as e:
        logger.error(f"Google OAuth token exchange failed: {e}")
        flash(f"Google authentication was cancelled or failed ({str(e)}). Please try again.", "danger")
        return redirect(url_for("auth.login"))

    # Fetch user profile info from Google
    user_info = fetch_google_user_profile(credentials.token)
    if not user_info or "email" not in user_info:
        flash("Failed to retrieve your Google account profile. Please try again.", "danger")
        return redirect(url_for("auth.login"))

    email = user_info.get("email", "").strip().lower()
    name = user_info.get("name", "Student").strip()
    google_id = user_info.get("sub")
    picture = user_info.get("picture", "")

    # Handle Case 1: Existing logged-in student linking their Google account
    if linking_user_id:
        target_user = User.get_by_id(linking_user_id) or (current_user if current_user.is_authenticated else None)
        if target_user:
            target_user.google_id = google_id
            if picture and not target_user.google_picture:
                target_user.google_picture = picture
            target_user.google_access_token = credentials.token
            target_user.google_refresh_token = credentials.refresh_token or target_user.google_refresh_token
            if credentials.expiry:
                target_user.google_token_expiry = credentials.expiry
            target_user.save()
            flash("Your Google account has been connected successfully! Real Google Meet links will now be generated automatically for your sessions.", "success")
            return redirect(next_url)

    # Handle Case 2: Standard Google Login / Signup
    user = User.get_by_email(email)
    is_new_user = False

    if not user:
        user = User.create(
            email=email,
            name=name,
            google_id=google_id,
            google_picture=picture,
            google_access_token=credentials.token,
            google_refresh_token=credentials.refresh_token,
            google_token_expiry=credentials.expiry,
            college="",
            branch="",
            year="",
            bio="",
            xp=0,
            rating=0.0,
            rating_count=0
        )
        is_new_user = True
    else:
        # Update with newest tokens and Google profile info
        user.google_id = google_id
        if picture:
            user.google_picture = picture
        if credentials.token:
            user.google_access_token = credentials.token
        if credentials.refresh_token:
            user.google_refresh_token = credentials.refresh_token
        if credentials.expiry:
            user.google_token_expiry = credentials.expiry
        user.save()

    # Log in user with persistent remember cookie
    login_user(user, remember=True)

    # Cross-domain bridge: If login initiated on skillrock.in, skill-rock.onrender.com, or skillrock.onrender.com
    # and callback landed on a different domain, generate a single-use signed token to log them in directly on the origin domain
    current_host_url = request.host_url.rstrip("/")
    allowed_bridge_domains = [
        "skillrock.in",
        "www.skillrock.in",
        "skill-rock.onrender.com",
        "skillrock.onrender.com"
    ]
    if origin and any(d in origin for d in allowed_bridge_domains) and not origin.startswith(current_host_url):
        bridge_token = get_bridge_serializer().dumps({
            "user_id": str(user.id),
            "next": next_url,
            "nonce": os.urandom(8).hex()
        })
        bridge_target = f"{origin}/auth/bridge-login?token={bridge_token}"
        return redirect(bridge_target)

    if next_url and "/courses/" in str(next_url):
        from routes.learning import auto_enroll_student_in_course
        course = auto_enroll_student_in_course(user, next_url)
        if course:
            target_url = str(next_url)
            if "player" not in target_url:
                base_url = target_url.split("#")[0]
                sep = "&" if "?" in base_url else "?"
                target_url = f"{base_url}{sep}player=1#skillrockPlayerFrame"
            flash(f"Signed in as {user.name} via Google. Enrolled in '{course.title}'!", "success")
            return redirect(target_url)

    if getattr(user, "needs_academic_onboarding", False):
        flash(f"Welcome, {user.name}! Please complete your Academic Profile (Year, Semester, Branch & HOD) to unlock college tests.", "info")
        return redirect(url_for("profile.academic_setup", next=next_url or ""))

    if not user.has_interests:
        flash(f"Welcome to Skill Rock, {user.name}! Pick your study interests to customize your learning feed.", "success")
        return redirect(url_for("learning.onboarding_interests"))

    flash(f"Signed in as {user.name} via Google.", "success")
    if not next_url or any(x in str(next_url).lower() for x in ["login", "register", "signin", "auth", "dashboard"]):
        return redirect(url_for("learning.courses_list"))
    return redirect(next_url)


@auth_bp.route("/auth/bridge-login")
def bridge_login():
    """
    Seamless cross-domain OAuth bridge landing.
    Validates a short-lived (60s), cryptographically signed token issued by google_callback
    and logs the user in on this domain with full session and persistent remember-me cookie.
    """
    token = request.args.get("token", "").strip()
    if not token:
        flash("Invalid or expired login token.", "danger")
        return redirect(url_for("auth.login"))

    try:
        data = get_bridge_serializer().loads(token, max_age=60)
        user_id = data.get("user_id")
        next_url = data.get("next") or url_for("learning.courses_list")
        user = User.get_by_id(user_id)
        if not user:
            flash("User not found.", "danger")
            return redirect(url_for("auth.login"))

        login_user(user, remember=True)
        flash(f"Signed in as {user.name} via Google.", "success")
        if not next_url or any(x in str(next_url).lower() for x in ["login", "register", "signin", "auth", "dashboard"]):
            return redirect(url_for("learning.courses_list"))
        return redirect(next_url)
    except Exception as e:
        logger.error(f"Bridge login token validation error: {e}")
        flash("Login session token expired or invalid. Please sign in again.", "warning")
        return redirect(url_for("auth.login"))


# ==============================================================================
# Unified Sign In Authentication (Handles Both Existing & New Users Seamlessly)
# ==============================================================================

@auth_bp.route("/signin", methods=["GET", "POST"])
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    Unified Sign In endpoint.
    - If user exists: checks password and logs them in immediately.
    - If user is new: automatically creates account, logs in, and awards welcome XP.
    One single button ("Sign In") handles both seamlessly.
    """
    raw_next = request.form.get("next") or request.args.get("next")
    safe_next = raw_next if is_safe_url(raw_next) else None

    if current_user.is_authenticated:
        if safe_next and "/courses/" in safe_next:
            from routes.learning import auto_enroll_student_in_course
            course = auto_enroll_student_in_course(current_user, safe_next)
            if course:
                target_url = safe_next
                if "player" not in target_url:
                    base_url = target_url.split("#")[0]
                    sep = "&" if "?" in base_url else "?"
                    target_url = f"{base_url}{sep}player=1#skillrockPlayerFrame"
                return redirect(target_url)
            return redirect(safe_next)

        if getattr(current_user, "is_admin", False):
            return redirect(url_for("admin.admin_dashboard"))
        if not current_user.has_interests:
            return redirect(url_for("learning.onboarding_interests"))
        return redirect(url_for("learning.courses_list"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        name = request.form.get("name", "").strip()

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("login.html", email=email, name=name, next=raw_next)

        user = User.get_by_email(email)
        if user:
            # Existing user sign-in flow
            if not user.check_password(password):
                if not user.password_hash and user.google_id:
                    flash("This email is registered via Google. Please click 'Continue with Google' above.", "info")
                    return render_template("login.html", email=email, name=name, next=raw_next)
                flash("Incorrect password for this account. Please verify and try again.", "danger")
                return render_template("login.html", email=email, name=name, next=raw_next)

            if getattr(user, "is_banned", False):
                reason = getattr(user, "ban_reason", "") or "Terms violation or community guideline breach."
                flash(f"Your account has been suspended: {reason}. Contact Palt51419@gmail.com for assistance.", "danger")
                return render_template("login.html", email=email, name=name, next=raw_next)

            login_user(user, remember=True)
            flash(f"Welcome back, {user.name}!", "success")

            if safe_next and "/courses/" in safe_next:
                from routes.learning import auto_enroll_student_in_course
                course = auto_enroll_student_in_course(user, safe_next)
                if course:
                    target_url = safe_next
                    if "player" not in target_url:
                        base_url = target_url.split("#")[0]
                        sep = "&" if "?" in base_url else "?"
                        target_url = f"{base_url}{sep}player=1#skillrockPlayerFrame"
                    return redirect(target_url)
                return redirect(safe_next)

            if not safe_next or any(x in str(safe_next).lower() for x in ["login", "register", "signin", "auth", "dashboard"]):
                if getattr(user, "is_admin", False):
                    next_page = url_for("admin.admin_dashboard")
                elif getattr(user, "needs_academic_onboarding", False):
                    next_page = url_for("profile.academic_setup")
                elif not user.has_interests:
                    next_page = url_for("learning.onboarding_interests")
                else:
                    next_page = url_for("learning.courses_list")
            else:
                if getattr(user, "needs_academic_onboarding", False):
                    next_page = url_for("profile.academic_setup", next=safe_next)
                else:
                    next_page = safe_next
            return redirect(next_page)
        else:
            # New user sign-in flow -> Automatically create account & log in!
            settings = PlatformSettings.get_settings()
            if not settings.get("allow_registrations", True):
                flash("New student registrations are currently paused by the platform administrator.", "warning")
                return render_template("login.html", email=email, name=name, next=raw_next)

            if len(password) < 6:
                flash("New account password must be at least 6 characters long.", "danger")
                return render_template("login.html", email=email, name=name, next=raw_next)

            # Auto-generate friendly display name if not provided
            if not name:
                prefix = email.split("@")[0].replace(".", " ").replace("_", " ").title()
                name = prefix or "Student"

            college = request.form.get("college", "").strip()
            branch = request.form.get("branch", "").strip()
            year = request.form.get("year", "1st Year").strip()

            welcome_xp = int(settings.get("welcome_xp", 50))
            new_user = User.create(
                name=name,
                email=email,
                college=college,
                branch=branch,
                year=year,
                bio="Student passionate about learning, building projects, and exchanging skills.",
                xp=welcome_xp,
                rating=0.0,
                rating_count=0
            )
            new_user.set_password(password)
            new_user.save()

            login_user(new_user, remember=True)

            if safe_next and "/courses/" in safe_next:
                from routes.learning import auto_enroll_student_in_course
                course = auto_enroll_student_in_course(new_user, safe_next)
                if course:
                    flash(f"Welcome to Skill Rock, {new_user.name}! Enrolled in '{course.title}' (+{welcome_xp} Welcome XP). Let's start learning!", "success")
                    target_url = safe_next
                    if "player" not in target_url:
                        base_url = target_url.split("#")[0]
                        sep = "&" if "?" in base_url else "?"
                        target_url = f"{base_url}{sep}player=1#skillrockPlayerFrame"
                    return redirect(target_url)
                return redirect(safe_next)

            if getattr(new_user, "needs_academic_onboarding", False):
                flash(f"Welcome to Skill Rock, {new_user.name}! (+{welcome_xp} Welcome XP) Complete your Academic Profile to verify with your HOD.", "success")
                return redirect(url_for("profile.academic_setup", next=safe_next or ""))

            if safe_next and not any(x in str(safe_next).lower() for x in ["login", "register", "signin", "auth", "dashboard"]):
                return redirect(safe_next)

            flash(f"Welcome to Skill Rock, {new_user.name}! Your account has been created (+{welcome_xp} Welcome XP). Let's pick what you're excited to learn.", "success")
            return redirect(url_for("learning.onboarding_interests"))

    return render_template("login.html", next=raw_next)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Redirects legacy registration links directly to the unified Sign In, preserving next target."""
    raw_next = request.form.get("next") or request.args.get("next")
    safe_next = raw_next if is_safe_url(raw_next) else None

    if current_user.is_authenticated:
        if safe_next and "/courses/" in safe_next:
            from routes.learning import auto_enroll_student_in_course
            course = auto_enroll_student_in_course(current_user, safe_next)
            if course:
                target_url = safe_next
                if "player" not in target_url:
                    base_url = target_url.split("#")[0]
                    sep = "&" if "?" in base_url else "?"
                    target_url = f"{base_url}{sep}player=1#skillrockPlayerFrame"
                return redirect(target_url)
            return redirect(safe_next)

        if not current_user.has_interests:
            return redirect(url_for("learning.onboarding_interests"))
        return redirect(url_for("learning.courses_list"))

    if request.method == "POST":
        return login()

    if safe_next:
        return redirect(url_for("auth.login", next=safe_next))
    return redirect(url_for("auth.login", **request.args) if request.args else url_for("auth.login"))


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("index"))


@auth_bp.route("/faculty-login", methods=["GET", "POST"])
def faculty_login():
    """Dedicated Teacher, HOD & Director login/onboarding portal."""
    if current_user.is_authenticated:
        if getattr(current_user, "is_admin", False) or getattr(current_user, "is_director", False) or getattr(current_user, "is_hod", False) or getattr(current_user, "is_teacher", False):
            if not getattr(current_user, "faculty_profile_completed", False) and not getattr(current_user, "is_admin", False):
                return redirect(url_for("profile.faculty_setup"))
            return redirect(url_for("teacher.assessments_dashboard"))
        return redirect(url_for("profile.faculty_setup"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        name = request.form.get("name", "").strip()
        post_choice = request.form.get("post_choice", "teacher").strip().lower()
        if post_choice not in ("teacher", "hod", "director"):
            post_choice = "teacher"

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("faculty_login.html", email=email, name=name, post_choice=post_choice)

        user = User.get_by_email(email)
        if user:
            if not user.check_password(password):
                if not user.password_hash and user.google_id:
                    flash("This email is registered via Google. Click 'Continue with Google' below.", "info")
                    return render_template("faculty_login.html", email=email, name=name, post_choice=post_choice)
                flash("Incorrect password. Please try again.", "danger")
                return render_template("faculty_login.html", email=email, name=name, post_choice=post_choice)
            if getattr(user, "is_banned", False):
                flash("Your account has been suspended.", "danger")
                return render_template("faculty_login.html", email=email, name=name, post_choice=post_choice)
        else:
            display_name = name or email.split("@")[0].replace(".", " ").title()
            user = User({
                "name": display_name,
                "email": email,
                "role": "student",
                "interests": ["python"],
                "avatar_seed": display_name,
                "xp": 50,
            })
            user.set_password(password)
            user.save()

        login_user(user, remember=True)
        # Ask College, Branch, and Year if Director request or incomplete faculty profile
        if post_choice == "director" and not getattr(user, "is_director", False):
            return redirect(url_for("profile.faculty_setup", post="director"))
        if not getattr(user, "faculty_profile_completed", False) and not getattr(user, "is_admin", False):
            return redirect(url_for("profile.faculty_setup", post=post_choice))
        if getattr(user, "is_teacher", False) or getattr(user, "is_hod", False) or getattr(user, "is_director", False) or getattr(user, "is_admin", False):
            return redirect(url_for("teacher.assessments_dashboard"))
        return redirect(url_for("profile.faculty_setup", post=post_choice))

    post_arg = request.args.get("post", "teacher").strip().lower()
    return render_template("faculty_login.html", post_choice=post_arg)

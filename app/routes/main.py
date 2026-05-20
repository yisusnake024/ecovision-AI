from flask import Blueprint, current_app, render_template
from flask_login import current_user, login_required

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("main/index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    supabase = current_app.extensions["supabase"]
    stats = supabase.get_stats(current_user.id)
    recent = supabase.get_classifications(current_user.id, limit=5)
    return render_template(
        "main/dashboard.html",
        stats=stats,
        recent=recent,
        user=current_user,
    )

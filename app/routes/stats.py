from flask import Blueprint, current_app, jsonify, render_template
from flask_login import current_user, login_required

stats_bp = Blueprint("stats", __name__)


@stats_bp.route("/")
@login_required
def overview():
    supabase = current_app.extensions["supabase"]
    stats = supabase.get_stats(current_user.id)
    return render_template("stats/overview.html", stats=stats)


@stats_bp.route("/api/data")
@login_required
def api_data():
    supabase = current_app.extensions["supabase"]
    return jsonify(supabase.get_stats(current_user.id))

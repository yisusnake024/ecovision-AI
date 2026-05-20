"""Registro de blueprints."""


def register_blueprints(app):
    from app.routes.auth import auth_bp
    from app.routes.detection import detection_bp
    from app.routes.main import main_bp
    from app.routes.realtime import realtime_bp
    from app.routes.hybrid import hybrid_bp
    from app.routes.stats import stats_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(detection_bp, url_prefix="/detect", strict_slashes=False)
    app.register_blueprint(realtime_bp, url_prefix="/realtime", strict_slashes=False)
    app.register_blueprint(hybrid_bp, url_prefix="/hybrid", strict_slashes=False)
    app.register_blueprint(stats_bp, url_prefix="/stats")

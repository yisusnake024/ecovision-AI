from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField
from wtforms.validators import DataRequired, Email, EqualTo, Length

auth_bp = Blueprint("auth", __name__)


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Contraseña", validators=[DataRequired(), Length(min=6)])
    remember = BooleanField("Recordarme")


class RegisterForm(FlaskForm):
    nombre = StringField("Nombre", validators=[DataRequired(), Length(min=2, max=80)])
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Contraseña", validators=[DataRequired(), Length(min=6)])
    confirm = PasswordField(
        "Confirmar contraseña",
        validators=[DataRequired(), EqualTo("password", message="Las contraseñas no coinciden.")],
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    from flask import current_app

    form = LoginForm()
    if form.validate_on_submit():
        supabase = current_app.extensions["supabase"]
        user = supabase.login(form.email.data, form.password.data)
        if user:
            login_user(user, remember=form.remember.data)
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.dashboard"))
        flash("Credenciales incorrectas.", "error")
    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    from flask import current_app

    form = RegisterForm()
    if form.validate_on_submit():
        supabase = current_app.extensions["supabase"]
        try:
            user = supabase.register(form.email.data, form.password.data, form.nombre.data)
            login_user(user)
            flash("¡Cuenta creada! Bienvenido a EcoVision AI.", "success")
            return redirect(url_for("main.dashboard"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
def logout():
    from app.services.supabase_service import SupabaseService

    SupabaseService.clear_session()
    logout_user()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("main.index"))

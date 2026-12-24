from flask import abort, current_app, g, redirect, render_template, request, url_for

from application import auth
from application.decorators import login_required
from application.extensions import limiter
from application.flash import Flash
from application.mail import send_email
from application.responses import redirect_to

from . import auth_bp
from .forms import change_password_form, delete_account_form, forgot_form, login_form, register_form, reset_form


def _next_url():
    """Only same-site paths are allowed, so ?next= can't send people elsewhere."""
    target = request.values.get("next", "")
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("core_bp.home")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if g.user:
        return redirect(_next_url())
    form = login_form()
    if form.submitted():
        result = auth.authenticate(form["email"].clean, form["password"].clean)
        if result:
            auth.login(result.data["user"])
            return redirect_to(_next_url(), reload=True)
        form.error = result.message
    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def register():
    if not current_app.config["ALLOW_REGISTRATION"]:
        abort(404)
    form = register_form()
    if form.submitted():
        data = form.data
        result = auth.create_user(data["username"], data["email"], data["password"])
        if result:
            auth.login(result.data["user"])
            Flash.ok("Welcome!")
            return redirect_to(_next_url(), reload=True)
        form.error = result.message
    return render_template("auth/register.html", form=form)


@auth_bp.post("/logout")
def logout():
    auth.logout()
    return redirect_to(url_for("core_bp.home"), reload=True)


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def forgot_password():
    form = forgot_form()
    if form.submitted():
        result = auth.start_password_reset(form["email"].clean)
        if result.data:
            user = result.data["user"]
            link = url_for("auth_bp.reset_password", user_id=user.id, token=result.data["token"], _external=True)
            send_email(user.email, "Reset your password", template="emails/password_reset.html", link=link,
                       user=user)
        Flash.info(result.message)
        return redirect_to(url_for("auth_bp.login"))
    return render_template("auth/forgot_password.html", form=form)


@auth_bp.route("/reset-password/<user_id>/<token>", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def reset_password(user_id, token):
    if not auth.user_for_reset_token(user_id, token):
        Flash.error("This reset link is invalid or has expired.")
        return redirect(url_for("auth_bp.forgot_password"))
    form = reset_form()
    if form.submitted():
        result = auth.finish_password_reset(user_id, token, form["password"].clean)
        if result:
            Flash.ok(result.message)
            return redirect_to(url_for("auth_bp.login"))
        form.error = result.message
    return render_template("auth/reset_password.html", form=form)


@auth_bp.get("/account")
@login_required
def account():
    return render_template("auth/account.html", password_form=change_password_form(),
                           delete_form=delete_account_form())


@auth_bp.post("/account/password")
@login_required
@limiter.limit("10 per minute")
def change_password():
    form = change_password_form()
    if form.submitted():
        result = auth.change_password(g.user, form["current_password"].clean, form["new_password"].clean)
        if result:
            auth.login(g.user)  # keep this session, drop the others
            Flash.ok(result.message)
            return redirect_to(url_for("auth_bp.account"), reload=True)
        form.error = result.message
    return render_template("auth/account.html", password_form=form, delete_form=delete_account_form()), 422


@auth_bp.post("/account/delete")
@login_required
@limiter.limit("5 per minute")
def delete_account():
    form = delete_account_form()
    if form.submitted():
        result = auth.delete_account(g.user, form["password"].clean)
        if result:
            auth.logout()
            Flash.info(result.message)
            return redirect_to(url_for("core_bp.home"), reload=True)
        form.error = result.message
    return render_template("auth/account.html", password_form=change_password_form(), delete_form=form), 422

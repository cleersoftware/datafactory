from application.constants import PASSWORD_MIN_LENGTH
from application.forms import Form, InputField


def login_form():
    return Form([
        InputField("email", "Email", type="email", required=True, autocomplete="email"),
        InputField("password", "Password", type="password", required=True, autocomplete="current-password"),
    ], submit="Log in")


def register_form():
    return Form([
        InputField("username", "Username", required=True, autocomplete="username", max_length=50),
        InputField("email", "Email", type="email", required=True, autocomplete="email"),
        InputField("password", "Password", type="password", required=True, autocomplete="new-password",
                   help=f"At least {PASSWORD_MIN_LENGTH} characters."),
    ], submit="Create account")


def forgot_form():
    return Form([InputField("email", "Email", type="email", required=True, autocomplete="email")],
                submit="Send reset link")


def reset_form():
    return Form([
        InputField("password", "New password", type="password", required=True, autocomplete="new-password",
                   help=f"At least {PASSWORD_MIN_LENGTH} characters."),
    ], submit="Set password")


def change_password_form():
    return Form([
        InputField("current_password", "Current password", type="password", required=True,
                   autocomplete="current-password"),
        InputField("new_password", "New password", type="password", required=True, autocomplete="new-password"),
    ], submit="Change password")


def delete_account_form():
    return Form([
        InputField("password", "Confirm with your password", type="password", required=True,
                   autocomplete="current-password"),
    ], submit="Delete my account")

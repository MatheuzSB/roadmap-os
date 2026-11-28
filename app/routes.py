import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone

from email_validator import EmailNotValidError, validate_email
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_user, logout_user, login_required
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import LoginAttempt, Task, User, UserState

main = Blueprint("main", __name__)

# Somente os campos usados pelo roadmap podem ser persistidos no servidor.
# PIN/salt foram removidos: a autenticação é feita pela conta Flask.
ROADMAP_STATE_KEYS = {
    "d", "n", "day", "pj", "lab", "gq", "ga", "labv",
    "ms", "ev", "ct", "dn", "start",
}
MAX_STATE_BYTES = 1_000_000
LOGIN_ATTEMPT_LIMIT = 10
LOGIN_ATTEMPT_WINDOW = timedelta(minutes=15)
LOGIN_ATTEMPT_RETENTION = timedelta(hours=24)


def _login_attempt_key():
    remote = request.remote_addr or "unknown"
    secret = current_app.config["SECRET_KEY"].encode("utf-8")
    return hmac.new(secret, remote.encode("utf-8"), hashlib.sha256).hexdigest()


@main.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.workspace"))
    return redirect(url_for("main.login"))


@main.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.workspace"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        raw_email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")

        if not username or len(username) > 80:
            flash("Nome de usuário inválido.")
            return redirect(url_for("main.register"))

        try:
            email = validate_email(
                raw_email, check_deliverability=False
            ).normalized
        except EmailNotValidError:
            flash("Endereço de e-mail inválido.")
            return redirect(url_for("main.register"))

        if len(email) > 120:
            flash("O e-mail não pode ultrapassar 120 caracteres.")
            return redirect(url_for("main.register"))

        if len(password) < 12:
            flash("A senha precisa ter pelo menos 12 caracteres.")
            return redirect(url_for("main.register"))

        if password != confirmation:
            flash("As senhas não coincidem.")
            return redirect(url_for("main.register"))

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Nome de usuário ou e-mail já cadastrado.")
            return redirect(url_for("main.register"))

        flash("Cadastro realizado com sucesso. Entre para continuar.")
        return redirect(url_for("main.login"))

    return render_template("register.html")


@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.workspace"))

    if request.method == "POST":
        now = datetime.now(timezone.utc)
        key_hash = _login_attempt_key()
        cutoff = now - LOGIN_ATTEMPT_WINDOW
        retention_cutoff = now - LOGIN_ATTEMPT_RETENTION

        LoginAttempt.query.filter(
            LoginAttempt.created_at < retention_cutoff
        ).delete(synchronize_session=False)
        db.session.commit()

        attempts = LoginAttempt.query.filter(
            LoginAttempt.key_hash == key_hash,
            LoginAttempt.created_at >= cutoff,
        ).count()

        if attempts >= LOGIN_ATTEMPT_LIMIT:
            flash("Muitas tentativas. Aguarde 15 minutos antes de tentar novamente.")
            return render_template("login.html"), 429

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            LoginAttempt.query.filter_by(key_hash=key_hash).delete(
                synchronize_session=False
            )
            db.session.commit()
            login_user(user, remember=False, fresh=True)
            return redirect(url_for("main.workspace"))

        db.session.add(LoginAttempt(key_hash=key_hash))
        db.session.commit()
        flash("E-mail ou senha incorretos.")

    return render_template("login.html")


@main.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Você saiu da sua conta.")
    return redirect(url_for("main.login"))


@main.route("/workspace")
@login_required
def workspace():
    return render_template("roadmap.html")


@main.route("/dashboard")
@login_required
def dashboard():
    tasks = Task.query.filter_by(user_id=current_user.id).order_by(
        Task.created_at.desc()
    ).all()
    return render_template("dashboard.html", tasks=tasks)


@main.route("/tasks/create", methods=["POST"])
@login_required
def create_task():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()

    if not title or len(title) > 150:
        flash("Título inválido.")
        return redirect(url_for("main.dashboard"))

    if len(description) > 2000:
        flash("A descrição não pode ultrapassar 2000 caracteres.")
        return redirect(url_for("main.dashboard"))

    task = Task(
        title=title,
        description=description,
        user_id=current_user.id,
    )
    db.session.add(task)
    db.session.commit()
    flash("Tarefa criada!")
    return redirect(url_for("main.dashboard"))


@main.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None or task.user_id != current_user.id:
        abort(404)

    task.completed = not task.completed
    db.session.commit()
    return redirect(url_for("main.dashboard"))


@main.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None or task.user_id != current_user.id:
        abort(404)

    db.session.delete(task)
    db.session.commit()
    flash("Tarefa excluída.")
    return redirect(url_for("main.dashboard"))


@main.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None or task.user_id != current_user.id:
        abort(404)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not title or len(title) > 150:
            flash("Título inválido.")
            return redirect(url_for("main.edit_task", task_id=task.id))

        if len(description) > 2000:
            flash("A descrição não pode ultrapassar 2000 caracteres.")
            return redirect(url_for("main.edit_task", task_id=task.id))

        task.title = title
        task.description = description
        db.session.commit()
        flash("Tarefa atualizada!")
        return redirect(url_for("main.dashboard"))

    return render_template("edit_task.html", task=task)


@main.route("/api/state", methods=["GET"])
def get_roadmap_state():
    if not current_user.is_authenticated:
        return jsonify(error="authentication_required"), 401

    state = UserState.query.filter_by(user_id=current_user.id).first()
    return jsonify(
        exists=state is not None,
        state=state.data if state is not None else {},
    )


@main.route("/api/state", methods=["PUT"])
def save_roadmap_state():
    if not current_user.is_authenticated:
        return jsonify(error="authentication_required"), 401

    if not request.is_json:
        return jsonify(error="content_type_must_be_application_json"), 415

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="state_must_be_a_json_object"), 400

    data = {
        key: value
        for key, value in payload.items()
        if key in ROADMAP_STATE_KEYS
    }

    dictionary_fields = {"d", "n", "day", "pj", "lab", "ga", "ms", "ct", "dn"}
    list_fields = {"gq", "ev"}
    if any(
        key in data and not isinstance(data[key], dict)
        for key in dictionary_fields
    ):
        return jsonify(error="invalid_state_field_type"), 400
    if any(
        key in data and not isinstance(data[key], list)
        for key in list_fields
    ):
        return jsonify(error="invalid_state_field_type"), 400
    if "labv" in data and (
        isinstance(data["labv"], bool) or not isinstance(data["labv"], int)
    ):
        return jsonify(error="invalid_state_field_type"), 400
    date_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    if "start" in data and (
        not isinstance(data["start"], str)
        or not date_pattern.fullmatch(data["start"])
    ):
        return jsonify(error="invalid_state_field_type"), 400

    if "dn" in data:
        if any(
            not isinstance(key, str)
            or not date_pattern.fullmatch(key)
            or not isinstance(value, str)
            or len(value) > 20_000
            for key, value in data["dn"].items()
        ):
            return jsonify(error="invalid_daily_note"), 400

    if "ev" in data:
        for event in data["ev"]:
            if (
                not isinstance(event, dict)
                or not isinstance(event.get("d"), str)
                or not date_pattern.fullmatch(event["d"])
                or not isinstance(event.get("t"), str)
                or len(event["t"]) > 250
                or not isinstance(event.get("y"), str)
                or len(event["y"]) > 50
            ):
                return jsonify(error="invalid_calendar_event"), 400

    try:
        encoded = json.dumps(
            data, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
    except (TypeError, ValueError):
        return jsonify(error="invalid_json_state"), 400

    if len(encoded) > MAX_STATE_BYTES:
        return jsonify(error="state_too_large"), 413

    state = UserState.query.filter_by(user_id=current_user.id).first()
    if state is None:
        state = UserState(user_id=current_user.id, data=data)
        db.session.add(state)
    else:
        state.data = data

    db.session.commit()
    return jsonify(saved=True)


@main.route("/manifest.webmanifest")
def manifest():
    response = send_from_directory(
        current_app.static_folder, "manifest.webmanifest",
        mimetype="application/manifest+json",
    )
    response.headers["Cache-Control"] = "public, max-age=3600"
    return response


@main.route("/sw.js")
def service_worker():
    response = send_from_directory(
        current_app.static_folder, "sw.js",
        mimetype="application/javascript",
    )
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-cache"
    return response

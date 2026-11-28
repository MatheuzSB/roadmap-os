from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort
)
from flask_login import (
    login_user, logout_user, login_required, current_user
)
from email_validator import validate_email, EmailNotValidError

from app import db
from app.models import User, Task
from sqlalchemy.exc import IntegrityError

main = Blueprint("main", __name__)


@main.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    return redirect(url_for("main.login"))


@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")

        if not username or len(username) > 80:
            flash("Nome de usuário inválido.")
            return redirect(url_for("main.register"))

        try:
            email = validate_email(email, check_deliverability=False).normalized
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

        if User.query.filter_by(username=username).first():
            flash("Nome de usuário já cadastrado.")
            return redirect(url_for("main.register"))

        if User.query.filter_by(email=email).first():
            flash("E-mail já cadastrado.")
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
        

        flash("Cadastro realizado com sucesso!")
        return redirect(url_for("main.login"))

    return render_template("register.html")


@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("main.dashboard"))

        flash("E-mail ou senha incorretos.")

    return render_template("login.html")


@main.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Você saiu da sua conta.")
    return redirect(url_for("main.login"))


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
        user_id=current_user.id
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



import pytest

from app import create_app, db
from app.models import User, Task


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "test-secret-key"
    })

    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def create_user(email, username):
    user = User(username=username, email=email)
    user.set_password("senha-segura-123")
    db.session.add(user)
    db.session.commit()
    return user


def test_register_page(client):
    response = client.get("/register")
    assert response.status_code == 200


def test_login_page(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_user_password_hash(app):
    with app.app_context():
        user = User(username="teste", email="teste@example.com")
        user.set_password("senha-segura-123")

        assert user.password_hash != "senha-segura-123"
        assert user.check_password("senha-segura-123")
        assert not user.check_password("senha-errada")


def test_user_task_isolation(app):
    with app.app_context():
        user1 = create_user("um@example.com", "usuario1")
        user2 = create_user("dois@example.com", "usuario2")

        task = Task(
            title="Tarefa privada",
            user_id=user1.id
        )

        db.session.add(task)
        db.session.commit()

        user2_tasks = Task.query.filter_by(user_id=user2.id).all()

        assert len(user2_tasks) == 0


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")

    assert response.status_code == 302


def test_create_task(client, app):
    with app.app_context():
        create_user("criar@example.com", "criador")

    client.post("/login", data={
        "email": "criar@example.com",
        "password": "senha-segura-123"
    })

    response = client.post("/tasks/create", data={
        "title": "Estudar Python",
        "description": "Praticar Flask e SQLAlchemy"
    })

    assert response.status_code == 302

    response = client.get("/dashboard")
    assert b"Estudar Python" in response.data


def test_edit_task(client, app):
    with app.app_context():
        user = create_user("editar@example.com", "editor")
        task = Task(title="Título antigo", user_id=user.id)
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    client.post("/login", data={
        "email": "editar@example.com",
        "password": "senha-segura-123"
    })

    response = client.post(f"/tasks/{task_id}/edit", data={
        "title": "Título atualizado",
        "description": "Nova descrição"
    })

    assert response.status_code == 302

    with app.app_context():
        task = db.session.get(Task, task_id)
        assert task.title == "Título atualizado"
        assert task.description == "Nova descrição"


def test_delete_task(client, app):
    with app.app_context():
        user = create_user("excluir@example.com", "excluidor")
        task = Task(title="Tarefa para excluir", user_id=user.id)
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    client.post("/login", data={
        "email": "excluir@example.com",
        "password": "senha-segura-123"
    })

    response = client.post(f"/tasks/{task_id}/delete")

    assert response.status_code == 302

    with app.app_context():
        assert db.session.get(Task, task_id) is None


def test_user_cannot_edit_another_users_task(client, app):
    with app.app_context():
        owner = create_user("dono@example.com", "dono")
        create_user("outro@example.com", "outro")

        task = Task(title="Tarefa privada", user_id=owner.id)
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    client.post("/login", data={
        "email": "outro@example.com",
        "password": "senha-segura-123"
    })

    response = client.post(f"/tasks/{task_id}/edit", data={
        "title": "Tentativa de invasão",
        "description": "Alteração não autorizada"
    })

    assert response.status_code == 404


def test_user_cannot_delete_another_users_task(client, app):
    with app.app_context():
        owner = create_user("proprietario@example.com", "proprietario")
        create_user("visitante@example.com", "visitante")

        task = Task(title="Tarefa protegida", user_id=owner.id)
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    client.post("/login", data={
        "email": "visitante@example.com",
        "password": "senha-segura-123"
    })

    response = client.post(f"/tasks/{task_id}/delete")

    assert response.status_code == 404

    with app.app_context():
        assert db.session.get(Task, task_id) is not None

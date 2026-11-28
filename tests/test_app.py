import pytest

from app import create_app, db
from app.models import Task, User, UserState


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "test-secret-key",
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


def login(client, email):
    return client.post("/login", data={
        "email": email,
        "password": "senha-segura-123",
    })


def test_register_page(client):
    assert client.get("/register").status_code == 200


def test_login_page(client):
    assert client.get("/login").status_code == 200


def test_login_rate_limit_blocks_repeated_failures(client):
    for _ in range(10):
        response = client.post("/login", data={
            "email": "unknown@example.com",
            "password": "senha-incorreta",
        })
        assert response.status_code == 200
    limited = client.post("/login", data={
        "email": "unknown@example.com",
        "password": "senha-incorreta",
    })
    assert limited.status_code == 429


def test_register_creates_user_with_hashed_password(client, app):
    response = client.post("/register", data={
        "username": "novo_usuario",
        "email": "novo@example.com",
        "password": "senha-segura-123",
        "confirmation": "senha-segura-123",
    })
    assert response.status_code == 302
    with app.app_context():
        user = User.query.filter_by(email="novo@example.com").one()
        assert user.check_password("senha-segura-123")
        assert user.password_hash != "senha-segura-123"


def test_register_rejects_short_password(client):
    response = client.post("/register", data={
        "username": "fraco",
        "email": "fraco@example.com",
        "password": "curta",
        "confirmation": "curta",
    })
    assert response.status_code == 302
    assert client.get("/register").status_code == 200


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
        db.session.add(Task(title="Tarefa privada", user_id=user1.id))
        db.session.commit()
        assert Task.query.filter_by(user_id=user2.id).all() == []


def test_dashboard_requires_login(client):
    assert client.get("/dashboard").status_code == 302


def test_workspace_requires_login(client):
    assert client.get("/workspace").status_code == 302


def test_create_task(client, app):
    with app.app_context():
        create_user("criar@example.com", "criador")
    login(client, "criar@example.com")
    response = client.post("/tasks/create", data={
        "title": "Estudar Python",
        "description": "Praticar Flask e SQLAlchemy",
    })
    assert response.status_code == 302
    assert b"Estudar Python" in client.get("/dashboard").data


def test_edit_task(client, app):
    with app.app_context():
        user = create_user("editar@example.com", "editor")
        task = Task(title="Título antigo", user_id=user.id)
        db.session.add(task)
        db.session.commit()
        task_id = task.id
    login(client, "editar@example.com")
    response = client.post(f"/tasks/{task_id}/edit", data={
        "title": "Título atualizado",
        "description": "Nova descrição",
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
    login(client, "excluir@example.com")
    assert client.post(f"/tasks/{task_id}/delete").status_code == 302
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
    login(client, "outro@example.com")
    response = client.post(f"/tasks/{task_id}/edit", data={
        "title": "Tentativa de invasão",
        "description": "Alteração não autorizada",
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
    login(client, "visitante@example.com")
    assert client.post(f"/tasks/{task_id}/delete").status_code == 404
    with app.app_context():
        assert db.session.get(Task, task_id) is not None


def test_api_state_requires_authentication(client):
    response = client.get("/api/state")
    assert response.status_code == 401
    assert response.is_json


def test_api_saves_and_loads_private_state(client, app):
    with app.app_context():
        user = create_user("state@example.com", "stateuser")
        user_id = user.id
    login(client, "state@example.com")

    payload = {
        "d": {"0_0": True},
        "n": {"0": "Estudei funções"},
        "day": {"2026-11-28": {"0": True}},
        "pin": "legacy-pin-must-not-be-saved",
        "salt": "legacy-salt-must-not-be-saved",
        "untrusted": "must-be-dropped",
    }
    saved = client.put("/api/state", json=payload)
    assert saved.status_code == 200
    loaded = client.get("/api/state")
    assert loaded.status_code == 200
    assert loaded.json["exists"] is True
    assert loaded.json["state"]["d"] == {"0_0": True}
    assert "pin" not in loaded.json["state"]
    assert "salt" not in loaded.json["state"]
    assert "untrusted" not in loaded.json["state"]

    with app.app_context():
        state = UserState.query.filter_by(user_id=user_id).one()
        assert state.data["n"]["0"] == "Estudei funções"


def test_api_state_isolation_between_accounts(client, app):
    with app.app_context():
        create_user("one@example.com", "one")
        create_user("two@example.com", "two")

    login(client, "one@example.com")
    assert client.put("/api/state", json={"d": {"private": True}}).status_code == 200
    client.post("/logout")

    login(client, "two@example.com")
    response = client.get("/api/state")
    assert response.status_code == 200
    assert response.json == {"exists": False, "state": {}}


def test_api_rejects_non_object_state(client, app):
    with app.app_context():
        create_user("invalid@example.com", "invalid")
    login(client, "invalid@example.com")
    response = client.put("/api/state", json=["not", "an", "object"])
    assert response.status_code == 400


def test_api_rejects_invalid_field_types(client, app):
    with app.app_context():
        create_user("invalid-type@example.com", "invalidtype")
    login(client, "invalid-type@example.com")
    response = client.put("/api/state", json={"d": ["must", "be", "an", "object"]})
    assert response.status_code == 400


def test_pwa_routes_and_security_headers(client):
    manifest = client.get("/manifest.webmanifest")
    worker = client.get("/sw.js")
    assert manifest.status_code == 200
    assert worker.status_code == 200
    assert b"/workspace" in manifest.data
    assert worker.headers["Service-Worker-Allowed"] == "/"
    assert worker.headers["X-Content-Type-Options"] == "nosniff"


def test_csrf_blocks_api_state_without_token():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "WTF_CSRF_ENABLED": True,
        "SECRET_KEY": "csrf-test-secret",
    })
    with app.app_context():
        db.drop_all()
        db.create_all()
        user = User(username="csrfuser", email="csrf@example.com")
        user.set_password("senha-segura-123")
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    response = client.put("/api/state", json={"d": {"1": True}})
    assert response.status_code == 400
    with app.app_context():
        db.session.remove()
        db.drop_all()

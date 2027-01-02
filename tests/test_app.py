import pytest
from app import create_app, db, User, Category, Question, AnswerOption
from werkzeug.security import generate_password_hash


@pytest.fixture()
def client():
    # Build a fresh in-memory database for each test, so tests stay independent.
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
    })
    with app.test_client() as client:
        with app.app_context():
            db.drop_all()
            db.create_all()
            category = Category(name="Geography")
            db.session.add(category)
            db.session.flush()
            question = Question(category_id=category.category_id, question="Capital of France?", difficulty="easy")
            db.session.add(question)
            db.session.flush()
            db.session.add_all([
                AnswerOption(question_id=question.question_id, option_text="Paris", is_correct=True),
                AnswerOption(question_id=question.question_id, option_text="Rome", is_correct=False),
            ])
            db.session.commit()
        yield client


def register_and_login(client, email="player@example.com"):
    # Reuse this helper whenever a test needs a normal signed-in player.
    return client.post("/auth/register", json={
        "username": "player", "email": email, "password": "password123"
    })


def test_register_and_login(client):
    response = register_and_login(client)
    assert response.status_code == 201
    assert response.json["user"]["role"] == "player"


def test_duplicate_registration_is_rejected(client):
    register_and_login(client)
    response = client.post("/auth/register", json={
        "username": "another", "email": "player@example.com", "password": "password123"
    })
    assert response.status_code == 409


def test_questions_do_not_expose_correct_answer(client):
    # Public question data must not reveal which option is correct.
    response = client.get("/questions")
    assert response.status_code == 200
    assert "is_correct" not in str(response.json)
    assert len(response.json["questions"]) == 1


def test_player_cannot_add_question(client):
    register_and_login(client)
    response = client.post("/questions", json={
        "category_id": 1, "question": "New question?", "options": ["A", "B"], "correct_answer": "A"
    })
    assert response.status_code == 403


def test_quiz_scoring_and_attempt_ownership(client):
    # Check the full quiz flow, including that the server returns the score.
    register_and_login(client)
    started = client.post("/attempts", json={"category_id": 1})
    assert started.status_code == 201
    attempt_id = started.json["attempt_id"]
    question = started.json["questions"][0]
    correct_option = question["options"][0]["id"]
    answer = client.post(f"/attempts/{attempt_id}/answers", json={
        "question_id": question["id"], "selected_option_id": correct_option
    })
    assert answer.status_code == 200
    finished = client.post(f"/attempts/{attempt_id}/submit")
    assert finished.status_code == 200
    assert finished.json["score"] == 1
    assert finished.json["total_questions"] == 1
    assert client.get(f"/attempts/{attempt_id}/result").json["score"] == 1


def create_admin_and_login(client):
    # Create an admin directly in the test database, then authenticate as that user.
    with client.application.app_context():
        admin = User(
            username="admin",
            email="admin@example.com",
            password_hash=generate_password_hash("adminpassword"),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()
    response = client.post("/auth/login", json={
        "email": "admin@example.com",
        "password": "adminpassword",
    })
    assert response.status_code == 200


def test_admin_question_list_includes_correct_answer_but_public_does_not(client):
    create_admin_and_login(client)
    response = client.get("/admin/questions")
    assert response.status_code == 200
    assert response.json["questions"][0]["options"][0]["is_correct"] is True
    public = client.get("/questions")
    assert public.status_code == 200
    assert "is_correct" not in str(public.json)


def test_admin_can_create_category_and_question(client):
    create_admin_and_login(client)
    category = client.post("/categories", json={"name": "Science"})
    assert category.status_code == 201
    question = client.post("/questions", json={
        "category_id": category.json["category"]["category_id"],
        "question": "Which planet is known as the Red Planet?",
        "options": ["Earth", "Mars", "Venus", "Jupiter"],
        "correct_answer": 1,
        "difficulty": "easy",
    })
    assert question.status_code == 201
    assert question.json["question"]["question"].startswith("Which planet")


def test_admin_routes_require_admin_role(client):
    # A regular player must be blocked from administrator-only endpoints.
    register_and_login(client)
    assert client.get("/admin/questions").status_code == 403
    assert client.get("/admin/users").status_code == 403


def test_question_difficulty_is_validated(client):
    create_admin_and_login(client)
    response = client.post("/questions", json={
        "category_id": 1,
        "question": "A test question?",
        "options": ["Yes", "No"],
        "correct_answer": 0,
        "difficulty": "expert",
    })
    assert response.status_code == 400


def test_category_cannot_be_deleted_when_questions_use_it(client):
    create_admin_and_login(client)
    response = client.delete("/categories/1")
    assert response.status_code == 409


def test_attempt_total_is_snapshotted_when_quiz_starts(client):
    register_and_login(client)
    started = client.post("/attempts", json={"category_id": 1})
    assert started.status_code == 201
    assert started.json["questions"]
    with client.application.app_context():
        attempt = db.session.get(__import__("app").QuizAttempt, started.json["attempt_id"])
        assert attempt.total_questions == 1


def test_suspended_user_cannot_log_in(client):
    register_and_login(client)
    with client.application.app_context():
        user = User.query.filter_by(email="player@example.com").first()
        user.is_suspended = True
        db.session.commit()
    client.post("/auth/logout")
    response = client.post("/auth/login", json={
        "email": "player@example.com", "password": "password123"
    })
    assert response.status_code == 401


def test_player_cannot_access_another_users_attempt(client):
    register_and_login(client)
    started = client.post("/attempts", json={"category_id": 1})
    attempt_id = started.json["attempt_id"]
    client.post("/auth/logout")
    client.post("/auth/register", json={
        "username": "second_player", "email": "second@example.com", "password": "password123"
    })
    response = client.get(f"/attempts/{attempt_id}/result")
    assert response.status_code == 404


def test_duplicate_category_name_is_rejected_case_insensitively(client):
    create_admin_and_login(client)
    response = client.post("/categories", json={"name": "geography"})
    assert response.status_code == 409


def test_registration_rejects_invalid_email_and_long_username(client):
    invalid_email = client.post("/auth/register", json={
        "username": "valid_name", "email": "not-an-email", "password": "password123"
    })
    assert invalid_email.status_code == 400
    long_username = client.post("/auth/register", json={
        "username": "x" * 51, "email": "long@example.test", "password": "password123"
    })
    assert long_username.status_code == 400


def test_question_rejects_duplicate_options(client):
    create_admin_and_login(client)
    response = client.post("/questions", json={
        "category_id": 1,
        "question": "A test question?",
        "options": ["Same", "Same"],
        "correct_answer": 0,
        "difficulty": "easy",
    })
    assert response.status_code == 400


def test_suspended_user_cannot_continue_using_active_session(client):
    register_and_login(client, "suspended_player@example.com")
    player = User.query.filter_by(username="player").first()
    player.is_suspended = True
    db.session.commit()
    response = client.get("/auth/me")
    assert response.status_code in (401, 302)

def test_admin_cannot_set_suspension_status_to_string(client):
    # Register a normal player first.
    client.post("/auth/register", json={
        "username": "validation_player",
        "email": "validation@example.com",
        "password": "password123"
    })

    # Find the player.
    player = User.query.filter_by(username="validation_player").first()

    # Log in as an administrator.
    create_admin_and_login(client)

    # Try to set suspension status using text instead of a Boolean.
    response = client.patch(
        f"/admin/users/{player.user_id}",
        json={"is_suspended": "false"}
    )

    # The application should reject the invalid value.
    assert response.status_code == 400

def test_admin_can_update_user_role(client):
    # Register a normal player.
     client.post("/auth/register", json={
        "username": "role_player",
        "email": "roleplayer@example.com",
        "password": "password123"
    })

    # Find the player's ID.
     with client.application.app_context():
        player = User.query.filter_by(username="role_player").first()
        player_id = player.user_id

    # Log in as an administrator.
     create_admin_and_login(client)

    # Change the player's role to admin.
     response = client.patch(
        f"/admin/users/{player_id}",
        json={"role": "admin"}
    )

     assert response.status_code == 200
     assert response.get_json()["user"]["role"] == "admin"

    # Verify the change was saved in the database.
     with client.application.app_context():
        updated_player = db.session.get(User, player_id)
        assert updated_player.role == "admin"
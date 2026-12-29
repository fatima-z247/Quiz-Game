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



def test_categories_report_only_playable_question_counts(client):
    response = client.get("/categories")
    assert response.status_code == 200
    assert response.json["categories"][0]["name"] == "Geography"
    assert response.json["categories"][0]["question_count"] == 1


def test_public_questions_hide_questions_without_two_options(client):
    with client.application.app_context():
        category = Category.query.filter_by(name="Geography").first()
        broken = Question(category_id=category.category_id, question="Question with no usable choices?")
        db.session.add(broken)
        db.session.commit()
    response = client.get("/questions")
    assert response.status_code == 200
    assert len(response.json["questions"]) == 1
    assert response.json["questions"][0]["question"] == "Capital of France?"


def test_attempt_cannot_start_when_category_has_no_playable_questions(client):
    register_and_login(client)
    with client.application.app_context():
        category = Category(name="Empty category")
        db.session.add(category)
        db.session.flush()
        question = Question(category_id=category.category_id, question="No choices yet?")
        db.session.add(question)
        db.session.commit()
        category_id = category.category_id
    response = client.post("/attempts", json={"category_id": category_id})
    assert response.status_code == 409
    assert "No active questions" in response.json["error"]


def test_seed_demo_data_creates_all_categories_questions_and_options(client):
    runner = client.application.test_cli_runner()
    result = runner.invoke(args=["seed-demo-data"])
    assert result.exit_code == 0
    second_run = runner.invoke(args=["seed-demo-data"])
    assert second_run.exit_code == 0
    with client.application.app_context():
        assert Category.query.count() == 4
        sample_questions = Question.query.filter(
            Question.question.in_([
                "What is the capital of France?",
                "Which is the largest ocean on Earth?",
                "What is the capital city of Japan?",
                "How many continents are commonly recognised on Earth?",
                "Which country is home to the city of Petra?",
                "How many players does a football team have on the pitch?",
                "In which sport is Wimbledon a major tournament?",
                "How many points is a free throw worth in basketball?",
                "The Tour de France is associated with which sport?",
                "How many stumps are used at one end of a cricket pitch?",
                "Which ancient civilisation built the pyramids at Giza?",
                "In which year did the Second World War end?",
                "Who was the first person to walk on the Moon?",
                "In which year was the Magna Carta sealed?",
                "Which city was the centre of the ancient Roman Empire?",
                "Which planet is known as the Red Planet?",
                "What gas do plants absorb from the atmosphere?",
                "What is the chemical formula for water?",
                "At what temperature does pure water boil at sea level?",
                "Which molecule carries genetic instructions in living organisms?",
            ])
        ).all()
        assert len(sample_questions) == 20
        assert all(question.is_active and len(question.options) == 4 for question in sample_questions)


def test_seed_demo_data_repairs_inactive_question_and_missing_options(client):
    runner = client.application.test_cli_runner()
    first_run = runner.invoke(args=["seed-demo-data"])
    assert first_run.exit_code == 0
    with client.application.app_context():
        question = Question.query.filter_by(
            question="Which planet is known as the Red Planet?"
        ).first()
        question.is_active = False
        db.session.query(AnswerOption).filter_by(
            question_id=question.question_id
        ).delete(synchronize_session=False)
        db.session.commit()

    second_run = runner.invoke(args=["seed-demo-data"])
    assert second_run.exit_code == 0
    with client.application.app_context():
        question = Question.query.filter_by(
            question="Which planet is known as the Red Planet?"
        ).first()
        assert question.is_active is True
        assert len(question.options) == 4
        assert sum(option.is_correct for option in question.options) == 1

# Read environment settings, such as the secret key and database location.
import os
from dotenv import load_dotenv
load_dotenv()

from datetime import datetime, timezone
from functools import wraps

# Flask handles routes, incoming requests, JSON responses and HTML pages.
from flask import Flask, jsonify, request, render_template
# SQLAlchemy lets us work with database tables through Python classes.
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, current_user, login_user, logout_user, login_required
)
from sqlalchemy import func
# Store password hashes, never users' plain-text passwords.
from werkzeug.security import generate_password_hash, check_password_hash

# Extensions are connected to the Flask app inside create_app().
db = SQLAlchemy()
login_manager = LoginManager()


# Application factory: creates the Flask app; tests can pass their own config.
def create_app(test_config=None):
    app = Flask(__name__)
    configured_secret = os.environ.get("SECRET_KEY")
    if not test_config and os.environ.get("FLASK_ENV") == "production" and not configured_secret:
        raise RuntimeError("SECRET_KEY must be set when FLASK_ENV=production.")
    # Central settings for sessions, database access and request-size limits.
    app.config.update(
        SECRET_KEY=configured_secret or "dev-only-change-this-secret",
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///quiz_game.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "False").lower() in ("1", "true", "yes"),
        MAX_CONTENT_LENGTH=1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    # Attach the database and login extensions to this Flask application.
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = None

    # Flask-Login uses the saved user ID to reload the user from the database.
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    def error(message):
        return jsonify({"error": message})

    # Protect routes that require both a login and the administrator role.
    def admin_required(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role != "admin":
                return error("Administrator access required"), 403
            return fn(*args, **kwargs)
        return wrapper

    # Read a JSON object from the request; return None for missing or invalid JSON.
    def json_body():
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else None

    # Build a player-facing question response without revealing correct answers.
    def public_question(question):
        return {
            "id": question.question_id,
            "category_id": question.category_id,
            "question": question.question,
            "difficulty": question.difficulty,
            "options": [
                {"id": option.option_id, "option": option.option_text}
                for option in question.options
            ],
        }

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    # Authentication: register, log in, log out and identify the current user.
    @app.post("/auth/register")
    def register():
        data = json_body()
        if not data:
            return error("JSON request body is required."), 400
        username = str(data.get("username", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        # Check the submitted details before creating an account.
        email_domain = email.split("@", 1)[1] if email.count("@") == 1 else ""
        if (not username or len(username) > 50 or len(email) > 100
                or not email_domain or "." not in email_domain
                or len(password) < 8 or len(password) > 128):
            return error("Enter a username (1-50 characters), a valid email and a password of 8-128 characters."), 400
        if User.query.filter(func.lower(User.username) == username.lower()).first():
            return error("Username already exists."), 409
        if User.query.filter_by(email=email).first():
            return error("Email already registered."), 409
        user = User(
            username=username,
            email=email,
            # Hash the password before storing it in the users table.
            password_hash=generate_password_hash(password),
            role="player",
        )
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return jsonify({"message": "Registration successful.", "user": user.public_dict()}), 201

    @app.post("/auth/login")
    def login():
        data = json_body()
        if not data:
            return error("JSON request body is required."), 400
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        user = User.query.filter_by(email=email).first()
        if not user or user.is_suspended or not check_password_hash(user.password_hash, password):
            return error("Invalid email or password."), 401
        login_user(user)
        return jsonify({"message": "Login successful.", "user": user.public_dict()})

    @app.post("/auth/logout")
    @login_required
    def logout():
        logout_user()
        return jsonify({"message": "Logged out successfully."})

    @app.get("/auth/me")
    @login_required
    def me():
        return jsonify({"user": current_user.public_dict()})

    # Category endpoints: list, create, edit and delete categories.
    @app.get("/categories")
    def list_categories():
        categories = Category.query.order_by(Category.name.asc()).all()
        category_data = []
        for category in categories:
            active_questions = Question.query.filter_by(
                category_id=category.category_id, is_active=True
            ).all()
            playable_count = sum(1 for question in active_questions if len(question.options) >= 2)
            category_data.append({
                **category.public_dict(),
                "question_count": playable_count,
            })
        return jsonify({"categories": category_data})

    @app.post("/categories")
    @admin_required
    def add_category():
        data = json_body()
        name = str((data or {}).get("name", "")).strip()
        if not name or len(name) > 50:
            return error("Category name must contain 1-50 characters."), 400
        if Category.query.filter(func.lower(Category.name) == name.lower()).first():
            return error("Category already exists."), 409
        category = Category(name=name, description=(data or {}).get("description"))
        db.session.add(category)
        db.session.commit()
        return jsonify({"message": "Category added successfully.", "category": category.public_dict()}), 201

    @app.patch("/categories/<int:category_id>")
    @admin_required
    def edit_category(category_id):
        category = db.session.get(Category, category_id)
        if not category:
            return error("Category not found."), 404
        data = json_body()
        if not data or not str(data.get("name", "")).strip():
            return error("A category name is required."), 400
        new_name = str(data["name"]).strip()
        duplicate = Category.query.filter(func.lower(Category.name) == new_name.lower(), Category.category_id != category_id).first()
        if duplicate:
            return error("Category already exists."), 409
        category.name = new_name
        category.description = data.get("description")
        db.session.commit()
        return jsonify({"category": category.public_dict()})

    @app.delete("/categories/<int:category_id>")
    @admin_required
    def delete_category(category_id):
        category = db.session.get(Category, category_id)
        if not category:
            return error("Category not found."), 404
        if Question.query.filter_by(category_id=category_id).first() or QuizAttempt.query.filter_by(category_id=category_id).first():
            return error("Category is in use and cannot be deleted."), 409
        db.session.delete(category)
        db.session.commit()
        return jsonify({"message": "Category deleted successfully."})

    # Question endpoints: public responses hide correct answers; admin responses can show them.
    @app.get("/questions")
    def list_questions():
        query = Question.query.filter_by(is_active=True)
        category_id = request.args.get("category_id", type=int)
        difficulty = request.args.get("difficulty")
        if category_id:
            query = query.filter_by(category_id=category_id)
        if difficulty:
            query = query.filter_by(difficulty=difficulty.lower())
        questions = query.order_by(Question.question_id.asc()).all()
        # A playable question must have at least two answer options.
        questions = [question for question in questions if len(question.options) >= 2]
        return jsonify({"questions": [public_question(q) for q in questions]})

    @app.get("/questions/<int:question_id>")
    def get_question(question_id):
        question = db.session.get(Question, question_id)
        if not question or not question.is_active:
            return error("Question not found."), 404
        return jsonify({"question": public_question(question)})

    @app.get("/admin/questions")
    @admin_required
    def admin_questions():
        questions = Question.query.order_by(Question.question_id.desc()).all()
        return jsonify({"questions": [{
            "id": q.question_id,
            "category_id": q.category_id,
            "category_name": q.category.name,
            "question": q.question,
            "difficulty": q.difficulty,
            "is_active": q.is_active,
            "options": [{
                "id": option.option_id,
                "option": option.option_text,
                "is_correct": option.is_correct,
            } for option in q.options],
        } for q in questions]})

    # Shared validation for questions created or edited by an administrator.
    def validate_question_payload(data):
        if not data:
            return None, "JSON request body is required."
        category_id = data.get("category_id")
        question_text = str(data.get("question", "")).strip()
        options = data.get("options")
        correct_answer = data.get("correct_answer")
        if not isinstance(category_id, int) or not db.session.get(Category, category_id):
            return None, "A valid category_id is required."
        if not question_text or len(question_text) > 2000:
            return None, "Question text must contain 1-2000 characters."
        difficulty = str(data.get("difficulty") or "medium").lower()
        if difficulty not in ("easy", "medium", "hard"):
            return None, "difficulty must be easy, medium or hard."
        if (not isinstance(options, list) or len(options) < 2
                or any(not str(x).strip() or len(str(x)) > 500 for x in options)
                or len({str(x).strip().casefold() for x in options}) != len(options)):
            return None, "Provide at least two unique, non-empty options of at most 500 characters each."
        if isinstance(correct_answer, int):
            if correct_answer < 0 or correct_answer >= len(options):
                return None, "correct_answer index is outside the options list."
            correct_index = correct_answer
        else:
            matches = [i for i, option in enumerate(options) if str(option).strip() == str(correct_answer).strip()]
            if len(matches) != 1:
                return None, "correct_answer must match exactly one option or be its zero-based index."
            correct_index = matches[0]
        return (category_id, question_text, [str(x).strip() for x in options], correct_index, difficulty), None

    @app.post("/questions")
    @admin_required
    def add_question():
        values, problem = validate_question_payload(json_body())
        if problem:
            return error(problem), 400
        category_id, question_text, options, correct_index, difficulty = values
        question = Question(category_id=category_id, question=question_text, difficulty=difficulty)
        db.session.add(question)
        db.session.flush()
        for index, option_text in enumerate(options):
            db.session.add(AnswerOption(
                question_id=question.question_id,
                option_text=option_text,
                is_correct=(index == correct_index),
            ))
        db.session.commit()
        return jsonify({"message": "Question added successfully.", "question": public_question(question)}), 201

    @app.patch("/questions/<int:question_id>")
    @admin_required
    def edit_question(question_id):
        question = db.session.get(Question, question_id)
        if not question:
            return error("Question not found."), 404
        values, problem = validate_question_payload(json_body())
        if problem:
            return error(problem), 400
        category_id, question_text, options, correct_index, difficulty = values
        has_history = AttemptAnswer.query.filter_by(question_id=question_id).first() is not None
        if has_history:
            return error("This question has quiz history. Its answer options cannot be replaced; archive it and create a new question instead."), 409
        question.category_id = category_id
        question.question = question_text
        question.difficulty = difficulty
        AnswerOption.query.filter_by(question_id=question_id).delete()
        db.session.flush()
        for index, option_text in enumerate(options):
            db.session.add(AnswerOption(
                question_id=question_id,
                option_text=option_text,
                is_correct=(index == correct_index),
            ))
        db.session.commit()
        return jsonify({"message": "Question updated successfully.", "question": public_question(question)})

    @app.delete("/questions/<int:question_id>")
    @admin_required
    def delete_question(question_id):
        question = db.session.get(Question, question_id)
        if not question:
            return error("Question not found."), 404
        if AttemptAnswer.query.filter_by(question_id=question_id).first():
            question.is_active = False
            db.session.commit()
            return jsonify({"message": "Question archived because it appears in quiz history."})
        db.session.delete(question)
        db.session.commit()
        return jsonify({"message": "Question deleted successfully."})

    # Quiz attempts: start a quiz, save answers, submit and view results.
    @app.post("/attempts")
    @login_required
    def start_attempt():
        data = json_body() or {}
        category_id = data.get("category_id")
        if not isinstance(category_id, int) or not db.session.get(Category, category_id):
            return error("A valid category_id is required."), 400
        questions = Question.query.filter_by(
            category_id=category_id, is_active=True
        ).order_by(Question.question_id.asc()).all()
        # Do not start an attempt that would show a question with no usable choices.
        questions = [question for question in questions if len(question.options) >= 2]
        if not questions:
            return error("No active questions are available in this category."), 409
        attempt = QuizAttempt(user_id=current_user.user_id, category_id=category_id, total_questions=len(questions))
        db.session.add(attempt)
        db.session.commit()
        return jsonify({
            "attempt_id": attempt.attempt_id,
            "questions": [public_question(q) for q in questions],
        }), 201

    @app.post("/attempts/<int:attempt_id>/answers")
    @login_required
    def submit_answer(attempt_id):
        attempt = db.session.get(QuizAttempt, attempt_id)
        if not attempt or attempt.user_id != current_user.user_id:
            return error("Quiz attempt not found."), 404
        if attempt.completed_at:
            return error("This quiz attempt has already been submitted."), 409
        data = json_body()
        if not data or not isinstance(data.get("question_id"), int) or not isinstance(data.get("selected_option_id"), int):
            return error("question_id and selected_option_id are required."), 400
        question = db.session.get(Question, data["question_id"])
        option = db.session.get(AnswerOption, data["selected_option_id"])
        if not question or question.category_id != attempt.category_id or not option or option.question_id != question.question_id:
            return error("The question or selected option is invalid for this attempt."), 400
        if AttemptAnswer.query.filter_by(attempt_id=attempt_id, question_id=question.question_id).first():
            return error("An answer has already been recorded for this question."), 409
        answer = AttemptAnswer(
            attempt_id=attempt_id,
            question_id=question.question_id,
            selected_option_id=option.option_id,
            is_correct=option.is_correct,
        )
        db.session.add(answer)
        db.session.commit()
        return jsonify({"question_id": question.question_id, "message": "Answer recorded successfully."})

    @app.post("/attempts/<int:attempt_id>/submit")
    @login_required
    def finish_attempt(attempt_id):
        attempt = db.session.get(QuizAttempt, attempt_id)
        if not attempt or attempt.user_id != current_user.user_id:
            return error("Quiz attempt not found."), 404
        if attempt.completed_at:
            return error("This quiz attempt has already been submitted."), 409
        answers = AttemptAnswer.query.filter_by(attempt_id=attempt_id).all()
        # Calculate the score on the server using the saved answer records.
        attempt.score = sum(1 for answer in answers if answer.is_correct)
        attempt.completed_at = datetime.now(timezone.utc)
        db.session.commit()
        return jsonify({
            "attempt_id": attempt.attempt_id,
            "score": attempt.score,
            "total_questions": attempt.total_questions,
        })

    @app.get("/attempts/<int:attempt_id>/result")
    @login_required
    def attempt_result(attempt_id):
        attempt = db.session.get(QuizAttempt, attempt_id)
        if not attempt or attempt.user_id != current_user.user_id or not attempt.completed_at:
            return error("Quiz attempt not found."), 404
        return jsonify({
            "attempt_id": attempt.attempt_id,
            "score": attempt.score,
            "total_questions": attempt.total_questions,
        })

    @app.get("/attempts")
    @login_required
    def attempt_history():
        attempts = QuizAttempt.query.filter_by(user_id=current_user.user_id).order_by(QuizAttempt.started_at.desc()).all()
        return jsonify({"attempts": [a.public_dict() for a in attempts]})

    @app.get("/leaderboard")
    def leaderboard():
        rows = (
            db.session.query(User.username, func.sum(QuizAttempt.score).label("total_score"))
            .join(QuizAttempt, QuizAttempt.user_id == User.user_id)
            .filter(QuizAttempt.completed_at.is_not(None))
            .group_by(User.user_id, User.username)
            .order_by(func.sum(QuizAttempt.score).desc(), User.username.asc())
            .limit(20).all()
        )
        return jsonify({"leaderboard": [
            {"username": username, "total_score": int(total_score or 0)}
            for username, total_score in rows
        ]})

    # Admin endpoints for managing users and reviewing quiz attempts.
    @app.get("/admin/users")
    @admin_required
    def admin_users():
        users = User.query.order_by(User.created_at.desc()).all()
        return jsonify({"users": [u.public_dict() for u in users]})

    @app.patch("/admin/users/<int:user_id>")
    @admin_required
    def update_user(user_id):
        user = db.session.get(User, user_id)
        if not user:
            return error("User not found."), 404
        data = json_body() or {}
        if "is_suspended" in data:
            user.is_suspended = bool(data["is_suspended"])
        if "role" in data:
            if data["role"] not in ("player", "admin"):
                return error("role must be player or admin."), 400
            user.role = data["role"]
        db.session.commit()
        return jsonify({"user": user.public_dict()})

    @app.delete("/admin/users/<int:user_id>")
    @admin_required
    def delete_user(user_id):
        user = db.session.get(User, user_id)
        if not user:
            return error("User not found."), 404
        if user.user_id == current_user.user_id:
            return error("You cannot delete your own administrator account."), 409
        db.session.delete(user)
        db.session.commit()
        return jsonify({"message": "User deleted successfully."})

    @app.get("/admin/attempts")
    @admin_required
    def admin_attempts():
        attempts = QuizAttempt.query.order_by(QuizAttempt.started_at.desc()).all()
        return jsonify({"attempts": [{
            **a.public_dict(),
            "user_id": a.user_id,
            "username": a.user.username,
            "category_name": (db.session.get(Category, a.category_id).name if db.session.get(Category, a.category_id) else "Category"),
        } for a in attempts]})

    # Terminal command that adds the four demo categories and sample questions.
    @app.cli.command("seed-demo-data")
    def seed_demo_data_command():
        sample_data = {
            "Geography": [
                ("What is the capital of France?", ["Paris", "Rome", "Madrid", "Lisbon"], "Paris", "easy"),
                ("Which is the largest ocean on Earth?", ["Atlantic", "Indian", "Pacific", "Arctic"], "Pacific", "easy"),
                ("What is the capital city of Japan?", ["Seoul", "Tokyo", "Beijing", "Bangkok"], "Tokyo", "easy"),
                ("How many continents are commonly recognised on Earth?", ["Five", "Six", "Seven", "Eight"], "Seven", "easy"),
                ("Which country is home to the city of Petra?", ["Egypt", "Jordan", "Greece", "Turkey"], "Jordan", "medium"),
            ],
            "Sports": [
                ("How many players does a football team have on the pitch?", ["9", "10", "11", "12"], "11", "medium"),
                ("In which sport is Wimbledon a major tournament?", ["Cricket", "Tennis", "Golf", "Rugby"], "Tennis", "easy"),
                ("How many points is a free throw worth in basketball?", ["One", "Two", "Three", "Four"], "One", "easy"),
                ("The Tour de France is associated with which sport?", ["Running", "Cycling", "Swimming", "Rowing"], "Cycling", "easy"),
                ("How many stumps are used at one end of a cricket pitch?", ["Two", "Three", "Four", "Six"], "Three", "medium"),
            ],
            "History": [
                ("Which ancient civilisation built the pyramids at Giza?", ["Romans", "Ancient Egyptians", "Greeks", "Persians"], "Ancient Egyptians", "easy"),
                ("In which year did the Second World War end?", ["1943", "1944", "1945", "1946"], "1945", "medium"),
                ("Who was the first person to walk on the Moon?", ["Yuri Gagarin", "Neil Armstrong", "Buzz Aldrin", "John Glenn"], "Neil Armstrong", "easy"),
                ("In which year was the Magna Carta sealed?", ["1066", "1215", "1492", "1666"], "1215", "hard"),
                ("Which city was the centre of the ancient Roman Empire?", ["Athens", "Rome", "Alexandria", "Carthage"], "Rome", "easy"),
            ],
            "Science": [
                ("Which planet is known as the Red Planet?", ["Venus", "Mars", "Jupiter", "Mercury"], "Mars", "easy"),
                ("What gas do plants absorb from the atmosphere?", ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], "Carbon dioxide", "medium"),
                ("What is the chemical formula for water?", ["CO2", "H2O", "O2", "NaCl"], "H2O", "easy"),
                ("At what temperature does pure water boil at sea level?", ["0°C", "50°C", "100°C", "150°C"], "100°C", "easy"),
                ("Which molecule carries genetic instructions in living organisms?", ["DNA", "Glucose", "Starch", "Chlorophyll"], "DNA", "medium"),
            ],
        }
        created = 0
        repaired = 0
        for category_name, question_rows in sample_data.items():
            category = Category.query.filter(
                func.lower(Category.name) == category_name.lower()
            ).first()
            if not category:
                category = Category(name=category_name)
                db.session.add(category)
                db.session.flush()

            for question_text, options, correct, difficulty in question_rows:
                question = Question.query.filter_by(
                    category_id=category.category_id,
                    question=question_text,
                ).first()
                if not question:
                    question = Question(
                        category_id=category.category_id,
                        question=question_text,
                        difficulty=difficulty,
                    )
                    db.session.add(question)
                    db.session.flush()
                    created += 1
                elif not question.is_active:
                    # Re-running the demo seed restores the built-in demo questions.
                    question.is_active = True
                    repaired += 1

                # Never replace answer choices after a question has quiz history.
                has_history = AttemptAnswer.query.filter_by(
                    question_id=question.question_id
                ).first() is not None
                if not has_history:
                    existing_options = AnswerOption.query.filter_by(
                        question_id=question.question_id
                    ).all()
                    options_are_correct = (
                        len(existing_options) == len(options)
                        and {option.option_text: option.is_correct for option in existing_options}
                        == {option_text: option_text == correct for option_text in options}
                    )
                    if not options_are_correct:
                        for existing_option in existing_options:
                            db.session.delete(existing_option)
                        db.session.flush()
                        for option_text in options:
                            db.session.add(AnswerOption(
                                question_id=question.question_id,
                                option_text=option_text,
                                is_correct=(option_text == correct),
                            ))
                        repaired += 1

        db.session.commit()
        print(
            f"Demo data ready. Added {created} question(s); "
            f"repaired {repaired} existing question(s)."
        )

    # Show whether the selected database contains categories and playable questions.
    @app.cli.command("check-quiz-data")
    def check_quiz_data_command():
        categories = Category.query.order_by(Category.name.asc()).all()
        total_playable = 0
        print(f"Database: {db.engine.url.database or db.engine.url.drivername}")
        print(f"Categories found: {len(categories)}")
        for category in categories:
            active_questions = Question.query.filter_by(
                category_id=category.category_id, is_active=True
            ).all()
            playable = sum(1 for question in active_questions if len(question.options) >= 2)
            total_playable += playable
            print(f"- {category.name}: {playable} playable question(s)")
        print(f"Total playable questions: {total_playable}")
        if not categories or not total_playable:
            print("Run: flask --app app seed-demo-data")

    # Terminal command that creates database tables from the models below.
    @app.cli.command("init-db")
    def init_db_command():
        db.create_all()
        print("Database tables created.")

    # Terminal command for creating an administrator account securely.
    @app.cli.command("create-admin")
    def create_admin_command():
        import click
        username = click.prompt("Admin username")
        email = click.prompt("Admin email")
        password = click.prompt("Admin password", hide_input=True, confirmation_prompt=True)
        if len(password) < 12:
            raise click.ClickException("Use an admin password of at least 12 characters.")
        if User.query.filter((User.email == email.lower()) | (func.lower(User.username) == username.lower())).first():
            raise click.ClickException("Username or email already exists.")
        admin = User(
            username=username.strip(),
            email=email.strip().lower(),
            password_hash=generate_password_hash(password),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()
        print("Administrator account created.")

    # Create any missing tables while the Flask application context is active.
    with app.app_context():
        db.create_all()

    return app


# Database models: each class below represents a table.
# UserMixin provides the login methods expected by Flask-Login.
class User(UserMixin, db.Model):
    __tablename__ = "users"
    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="player")
    is_suspended = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    # One user can have many attempts; deleting the user also deletes those attempts.
    attempts = db.relationship("QuizAttempt", backref="user", cascade="all, delete-orphan")

    def get_id(self):
        return str(self.user_id)

    def public_dict(self):
        return {
            "user_id": self.user_id, "username": self.username,
            "email": self.email, "role": self.role,
            "is_suspended": self.is_suspended,
        }


# A category groups related questions, such as Geography or Science.
class Category(db.Model):
    __tablename__ = "categories"
    category_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)
    questions = db.relationship("Question", backref="category", cascade="all, delete-orphan")

    def public_dict(self):
        return {"category_id": self.category_id, "name": self.name, "description": self.description}


# Each question belongs to a category and can have several answer options.
class Question(db.Model):
    __tablename__ = "questions"
    question_id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.category_id"), nullable=False)
    question = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(10), nullable=False, default="medium")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    options = db.relationship("AnswerOption", backref="question", cascade="all, delete-orphan", order_by="AnswerOption.option_id")


# Stores one multiple-choice option and whether it is correct.
class AnswerOption(db.Model):
    __tablename__ = "answer_options"
    option_id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.question_id"), nullable=False)
    option_text = db.Column(db.Text, nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False, default=False)


# Records one user's quiz session, score and completion time.
class QuizAttempt(db.Model):
    __tablename__ = "quiz_attempts"
    attempt_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.category_id"), nullable=False)
    score = db.Column(db.Integer, nullable=False, default=0)
    total_questions = db.Column(db.Integer, nullable=False, default=0)
    started_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime)
    answers = db.relationship("AttemptAnswer", backref="attempt", cascade="all, delete-orphan")

    def public_dict(self):
        return {
            "attempt_id": self.attempt_id, "category_id": self.category_id,
            "score": self.score, "total_questions": self.total_questions,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


# Records the option selected for a question in a particular attempt.
class AttemptAnswer(db.Model):
    __tablename__ = "attempt_answers"
    attempt_answer_id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("quiz_attempts.attempt_id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.question_id"), nullable=False)
    selected_option_id = db.Column(db.Integer, db.ForeignKey("answer_options.option_id"), nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False, default=False)
    # Prevents duplicate answers to the same question in one attempt.
    __table_args__ = (db.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),)


# Create the Flask application when this module is imported or run.
app = create_app()

# Start the development server only when app.py is run directly.
if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")

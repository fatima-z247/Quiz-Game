# Quiz Game — Code walkthrough and learning notes

This guide explains the files in this repository in the order a developer should learn them. It is written for a beginner: it explains the purpose of each important statement, function, route, database field and frontend interaction.

> Reading note: comments belong beside meaningful statements and code blocks. Blank lines, braces and punctuation do not need repetitive comments; those are explained through the surrounding section. The source files remain readable, while this guide gives the fuller line-by-line-style explanation.

## 1. How the application fits together

The browser loads `templates/index.html`. That HTML loads `static/style.css` for appearance and `static/app.js` for behaviour. JavaScript sends HTTP requests (using `fetch`) to routes in `app.py`. Flask validates the request, uses SQLAlchemy to read or write SQLite records, then returns JSON. JavaScript reads that JSON and updates the page.

- **HTML** describes page structure and form controls.
- **CSS** controls layout, colours, spacing and responsive behaviour.
- **JavaScript** handles clicks, forms, API calls and page updates.
- **Flask/Python** implements the server-side rules and API.
- **SQLAlchemy** maps Python model classes to database tables.
- **SQLite** stores the persistent data.
- **pytest** checks expected behaviour automatically.
- **Bruno** sends API requests manually, independently of the browser UI.
- **GitHub Actions** runs the test suite when code is pushed or a pull request is opened.

## 2. `app.py` — Flask backend and database models

### Imports and shared objects

- `import os`: reads environment variables such as the secret key and database URL.
- `load_dotenv()`: loads values from a local `.env` file into the process environment. The actual secret file should not be committed.
- `datetime, timezone`: records quiz timestamps using timezone-aware UTC values.
- `wraps`: preserves the original function's name and metadata when a decorator wraps it.
- `Flask`: creates the web application.
- `jsonify`: serialises Python dictionaries/lists as JSON HTTP responses.
- `request`: gives access to incoming request data, such as JSON and query parameters.
- `render_template`: renders the HTML file in `templates/`.
- `SQLAlchemy`: provides the ORM used to query and save database records.
- `LoginManager`, `UserMixin`, `current_user`, `login_user`, `logout_user`, `login_required`: provide session-based authentication.
- `func`: exposes SQL functions such as case-insensitive comparisons and sums.
- `generate_password_hash` and `check_password_hash`: hash passwords and verify a submitted password without storing the original password.
- `db = SQLAlchemy()`: creates the shared database extension. It is connected to a Flask app later inside the application factory.
- `login_manager = LoginManager()`: creates the shared login/session extension.

### `create_app(test_config=None)` — application factory

The application factory creates and configures a Flask app. A factory is useful because tests can create a separate app with a temporary in-memory database.

- `Flask(__name__)`: constructs the app and lets Flask locate project resources.
- `os.environ.get("SECRET_KEY")`: reads the session-signing secret from the environment.
- The production check refuses to start if production mode has no configured secret. The fallback secret is for local development only; it must be replaced for a real deployment.
- `app.config.update(...)`: sets the session secret, database connection, cookie protections and maximum request size.
- `SQLALCHEMY_DATABASE_URI`: selects the database. The default is a local SQLite database file.
- `SESSION_COOKIE_HTTPONLY`: prevents ordinary browser JavaScript from reading the session cookie.
- `SESSION_COOKIE_SAMESITE="Lax"`: gives the cookie a SameSite policy that helps reduce cross-site request risks.
- `SESSION_COOKIE_SECURE`: sends the cookie only over HTTPS when enabled.
- `MAX_CONTENT_LENGTH`: limits request bodies to 1 MiB.
- `if test_config: app.config.update(test_config)`: allows tests to override settings before extensions initialise.
- `db.init_app(app)` and `login_manager.init_app(app)`: attach the extensions to this particular Flask app.
- `login_manager.login_view = None`: avoids redirecting API clients to a traditional login page when authentication is required.

### Login loader and helper functions

- `@login_manager.user_loader`: tells Flask-Login how to reload a user from the ID stored in the session.
- `load_user(user_id)`: converts the session ID to an integer and retrieves the matching User row.
- `error(message)`: standardises error responses as JSON with an `error` field.
- `admin_required(fn)`: creates an access-control decorator. `@login_required` first checks that someone is signed in; the wrapper then checks that their role is `admin`. A non-admin receives HTTP 403 (Forbidden).
- `@wraps(fn)`: keeps useful metadata from the protected route function.
- `json_body()`: reads JSON safely. It returns a dictionary only; missing, invalid or non-object JSON becomes `None`.
- `public_question(question)`: converts a question model into a player-safe dictionary. Notice that it returns option IDs and option text but deliberately does **not** include `is_correct`. This stops the public quiz API revealing the answer key.

### Basic page and health routes

- `@app.get("/")`: registers the home page for HTTP GET requests.
- `home()`: renders `index.html`.
- `@app.get("/health")`: creates a simple health-check endpoint.
- `health()`: returns JSON `{"status":"ok"}`; monitoring tools can use this to see whether the app responds.

### Authentication routes

**Registration — `POST /auth/register`**

1. `json_body()` reads the submitted JSON.
2. The route rejects a missing/invalid body with HTTP 400 (Bad Request).
3. Username and email are trimmed; email is converted to lowercase.
4. Basic validation checks required values, maximum lengths, email shape and password length.
5. Database queries reject duplicate usernames or emails with HTTP 409 (Conflict).
6. `generate_password_hash(password)` stores a one-way password hash, not the raw password.
7. `db.session.add(user)` stages a new record; `commit()` saves it.
8. `login_user(user)` starts a signed-in session after successful registration.
9. `jsonify(...), 201` returns a JSON success response and HTTP 201 (Created).

**Login — `POST /auth/login`**

- Reads email and password from JSON.
- Looks up the user by email.
- Rejects a missing account, suspended account or incorrect password with HTTP 401 (Unauthorised). The same generic message avoids revealing which part was wrong.
- `check_password_hash` compares the submitted password with the stored hash.
- `login_user(user)` establishes the session after successful verification.

**Logout — `POST /auth/logout`**

- `@login_required` means only a signed-in user can call it.
- `logout_user()` clears the Flask-Login session.
- Returns a JSON confirmation.

**Current user — `GET /auth/me`**

- Requires login.
- Returns the safe public user representation for the browser to restore the signed-in interface after a page reload.

### Category routes

- `GET /categories`: queries all categories sorted alphabetically and returns each category's public dictionary.
- `POST /categories`: admin-only. Validates the name, checks duplicates without case sensitivity, creates the row and returns HTTP 201.
- `PATCH /categories/<category_id>`: admin-only. Finds the category, validates the new name, rejects duplicates, updates name/description and commits.
- `DELETE /categories/<category_id>`: admin-only. Checks whether questions or attempts still refer to the category. If it is in use, returns HTTP 409 rather than breaking historical records; otherwise deletes it.

### Question routes and validation

- `GET /questions`: returns active questions only. Optional query parameters `category_id` and `difficulty` filter the result.
- `GET /questions/<question_id>`: returns one active question or HTTP 404.
- Both player-facing routes use `public_question`, so correct-answer flags are hidden.
- `GET /admin/questions`: admin-only. Returns the question bank including the correct-answer flag so authorised administrators can manage questions.

**`validate_question_payload(data)`**

This helper centralises validation for creating and editing questions:

- Requires a JSON object.
- Checks that `category_id` is an integer referring to a real category.
- Trims and length-checks the question text.
- Restricts difficulty to `easy`, `medium` or `hard`.
- Requires at least two non-empty, unique answer options, each within the length limit.
- Accepts the correct answer either as a zero-based option index or as text matching exactly one option.
- Returns the validated values and no error, or returns an error message. This avoids duplicating validation in create and edit routes.

**Create — `POST /questions`**

- Admin-only.
- Calls the validator and returns HTTP 400 if the data is invalid.
- Creates the Question row.
- `db.session.flush()` sends the insert to the database within the current transaction so the new question ID is available before the final commit.
- Loops over options with `enumerate`; the option whose index equals `correct_index` is marked correct.
- Commits the question and options together.

**Edit — `PATCH /questions/<question_id>`**

- Admin-only; first finds the question and validates the new payload.
- Checks whether an answer to this question already exists in historical attempts.
- If history exists, editing is blocked with HTTP 409. Changing an old question's options could make a past score misleading.
- If no history exists, updates the question, deletes old options, creates the replacement options and commits.

**Delete/archive — `DELETE /questions/<question_id>`**

- Admin-only.
- If the question appears in an attempt answer, it is archived by setting `is_active=False`. It remains available for historical records but is excluded from new player quizzes.
- If there is no history, the row can be deleted.

### Quiz attempt and scoring routes

**Start — `POST /attempts`**

- Requires login.
- Validates the category and retrieves its active questions.
- Refuses to start if the category has no active questions.
- Creates a QuizAttempt belonging to `current_user`.
- Stores `total_questions` at the start. This snapshot preserves the original quiz size even if an administrator later changes the question bank.
- Returns the attempt ID and player-safe question data.

**Save an answer — `POST /attempts/<attempt_id>/answers`**

- Requires login.
- Loads the attempt and verifies that it belongs to the current user. Other users receive HTTP 404.
- Rejects already-completed attempts.
- Validates that question and option IDs are integers.
- Checks that the question belongs to the attempt's category and that the selected option belongs to that question.
- Rejects a second answer for the same question.
- Saves the selected option and whether it was correct. The browser does not decide the score; the server reads correctness from the database.

**Finish — `POST /attempts/<attempt_id>/submit`**

- Requires login and verifies ownership.
- Rejects an attempt that has already been completed.
- Loads the recorded answers and counts those with `is_correct=True`.
- Stores the score and completion timestamp, then commits.
- Returns score and total question count.

**Read result/history**

- `GET /attempts/<id>/result`: only the owner can see a completed attempt's score.
- `GET /attempts`: returns the current user's attempts, newest first.
- These ownership checks stop one player reading another player's private results.

### Leaderboard and administrator routes

- `GET /leaderboard`: joins users to quiz attempts, includes completed attempts only, groups by user, sums scores, sorts highest score first and returns at most 20 entries.
- `GET /admin/users`: admin-only list of user accounts.
- `PATCH /admin/users/<id>`: admin-only suspend/restore or change a role after validating the role value.
- `DELETE /admin/users/<id>`: admin-only; prevents an administrator deleting their own currently signed-in account.
- `GET /admin/attempts`: admin-only overview combining attempt details with username and category name.

### CLI commands

Flask CLI commands are maintenance tasks run from the terminal rather than browser routes.

- `seed-demo-data`: defines four categories and five sample questions per category. It checks whether categories/questions already exist before inserting, so repeated runs do not duplicate the same seed questions. It commits and prints how many questions it added.
- `init-db`: calls `db.create_all()` to create missing tables from the SQLAlchemy models.
- `create-admin`: prompts for username, email and a hidden password; requires at least 12 characters; rejects duplicate username/email; hashes the password and creates a user with role `admin`.

### SQLAlchemy model classes

A model class represents a database table. A `db.Column` defines a column; `primary_key=True` makes a unique row identifier; `ForeignKey` links a row to another table; `relationship` gives Python-level navigation between related records.

- **User → `users`**: stores ID, username, email, password hash, role, suspension flag and creation time. `UserMixin` supplies Flask-Login behaviour. `get_id()` returns the session identifier. `public_dict()` deliberately excludes `password_hash`.
- **Category → `categories`**: stores category name and description. Its `questions` relationship connects a category to its questions.
- **Question → `questions`**: belongs to a category and stores question text, difficulty and active/archive status. Its `options` relationship loads answer options in ID order.
- **AnswerOption → `answer_options`**: belongs to one question and stores option text plus the private correctness flag.
- **QuizAttempt → `quiz_attempts`**: records which user played which category, score, question-count snapshot, start time and completion time. Its `answers` relationship links submitted answers.
- **AttemptAnswer → `attempt_answers`**: records one selected option for one question in one attempt. The unique constraint on `(attempt_id, question_id)` prevents duplicate answers to the same question in one attempt.

### Application startup

- `with app.app_context(): db.create_all()`: creates any missing tables while Flask's application context is active.
- `return app`: returns the configured app to the caller and to tests.
- `app = create_app()`: creates the normal application instance.
- `if __name__ == "__main__"`: runs the development server only when this file is executed directly.
- `debug=...`: debug mode is enabled only when `FLASK_DEBUG=1`; do not enable Flask debug mode on a public production server.

## 3. `templates/index.html` — page structure

- `<!doctype html>`: tells browsers to use modern HTML.
- `<html lang="en">`: declares the page language.
- The `head` contains character encoding, mobile viewport settings, description metadata, page title and the link to the stylesheet.
- `<main class="shell">`: wraps the visible application content.
- The header contains the eyebrow label, title and introduction.
- `section#auth`: login and registration forms. Their IDs are important because JavaScript selects them by ID.
- `form#login-form` and `form#register-form`: collect account details. The `name` attributes are used by JavaScript's FormData API to build the JSON request.
- `required`, `type="email"`, `minlength` and `maxlength` provide browser-side convenience validation. The backend must still validate independently.
- `section#game`: player area, initially hidden. It contains category selection, quiz display, results and attempt history.
- `section#admin`: administrator-only interface, initially hidden. JavaScript reveals it only when the authenticated user has the admin role; the backend still enforces admin permissions.
- The admin forms provide category and question creation. The dashboard containers are filled dynamically by JavaScript.
- The leaderboard section is public and is filled from the leaderboard API.
- The final script tag loads `/static/app.js`. Placing it near the end of the body means the HTML elements exist before the JavaScript attaches event listeners.

## 4. `static/style.css` — visual presentation

The stylesheet is compact, so read it as groups of CSS rules:

- `:root` sets the default font, text colour and page background.
- `*` with `box-sizing:border-box` makes element width calculations include padding and borders.
- `body` removes the browser's default outer margin.
- `.shell` centres the page and limits its maximum width.
- `header`, `.eyebrow`, `h1` and `.intro` style the page heading and introductory text.
- `.panel` gives each major section a white background, border, rounded corners, padding and subtle shadow.
- `.grid` uses CSS Grid; `auto-fit` and `minmax` allow columns to adapt to the available width.
- `form`, `input`, `select`, `textarea` and `button` style the controls.
- `.secondary` and `.danger` distinguish secondary and destructive actions.
- `.topline` aligns section headings and action buttons.
- `.options` and `.option` lay out multiple-choice answers.
- `.result` styles the score panel; `.message` and `.error` style feedback.
- `.admin-grid`, `.admin-card`, `.admin-section`, `.table-wrap`, `.admin-row` and `.row-actions` style the administrator dashboard.
- `[hidden]` ensures hidden sections are not displayed.
- `@media(max-width:540px)` changes margins, padding and admin-row layout on narrow screens.

CSS selectors beginning with a dot (for example `.panel`) target a class. Selectors beginning with `#` target an element ID. A property is the setting being changed; the value tells the browser how to apply it.

## 5. `static/app.js` — browser behaviour

### Shared state and selectors

- `const $ = selector => document.querySelector(selector)`: a short helper to find the first matching HTML element.
- `questions`: holds the questions returned by the server for the active quiz.
- `current`: zero-based index of the question currently displayed.
- `attemptId`: server-created ID for the current quiz attempt.
- `signedInUser`: the user object returned by the authentication API.

### API helper

`api(url, options={})` is the central function for talking to Flask:

1. Calls `fetch` with the URL and request options.
2. `credentials: "same-origin"` sends the session cookie for requests to this same website.
3. Sets JSON content type while preserving any extra headers.
4. Attempts to parse the response as JSON.
5. If the HTTP response is not successful, throws an Error using the server's error message.
6. Returns the parsed response body to the caller.

This keeps repeated HTTP handling in one place.

### Display helpers and safe text

- `message` writes authentication feedback into the page.
- `adminMessage` writes admin feedback and toggles an error CSS class.
- `escapeHtml` replaces HTML-sensitive characters before untrusted text is inserted into HTML strings. This helps prevent user-provided names/questions from being interpreted as markup.

### Loading and rendering functions

- `showGame(user)`: remembers the signed-in user, hides authentication, shows the player area, displays the username, reveals admin tools only for admins, then loads categories/history and (for admins) the admin dashboard.
- `loadCategories()`: requests `/categories`, turns each category into an HTML option, and fills both player and admin category dropdowns.
- `loadHistory()`: requests the signed-in user's attempts and displays score/total or an unfinished status.
- `loadBoard()`: requests the public leaderboard and creates ordered-list entries.
- `loadAdminDashboard()`: requests the admin question bank, users, attempts and categories in parallel using `Promise.all`; then renders the four admin panels. It uses event-data attributes on buttons so click handlers can identify which record should be edited/deleted/suspended.

### Form and click event handlers

An event listener waits for a browser action such as submit or click.

- Login and registration handlers call `preventDefault()` to stop the browser's normal page navigation, turn form values into an object, send JSON to the relevant authentication route, clear the form on success and call `showGame`.
- Logout calls the logout route and returns the interface to the authentication panel.
- Start quiz sends the selected category ID to `POST /attempts`, saves the returned attempt ID/questions and renders the first question.
- `renderQuestion()` updates progress text, question text, radio-button options and the button label.
- Submit answer checks that a radio option was selected, posts the question and option IDs, then either renders the next question or submits the attempt and displays the final score.
- Category form posts category details, resets on success and refreshes the category list/dashboard.
- Question form collects category, question, four options, correct-option index and difficulty, then posts them to the admin question route.
- Admin question click delegation handles archive and edit actions. Delegation means one listener on the containing element handles clicks on buttons created later by dynamic HTML.
- Admin category actions handle editing and deleting categories.
- Admin user actions handle suspend/restore and delete operations.
- Refresh buttons reload the dashboard or leaderboard.
- The final `api("/auth/me")` request checks whether a session already exists after a page reload; if so, it restores the signed-in interface.

### Important JavaScript concepts used here

- `async`: declares a function that can use asynchronous operations.
- `await`: waits for a Promise (such as a network request) before continuing that function.
- `Promise.all([...])`: starts multiple independent requests and waits for all of them.
- `map(...)`: transforms each array item into a new value.
- `join("")`: combines an array of HTML strings into one string.
- `try/catch`: handles errors without crashing the entire event handler.
- `?.`: optional chaining; safely accesses a property if the value exists.
- `dataset`: reads custom `data-*` attributes from HTML elements.
- `FormData`: reads named values from a form.
- `JSON.stringify`: converts a JavaScript object to JSON text for the HTTP request.
- `textContent`: inserts text without parsing it as HTML; `innerHTML` parses HTML markup and therefore requires care with untrusted values.

**A bug fix made while adding these notes:** the login, registration, category and question form handlers now save `e.currentTarget` in `formElement` before the first `await`. Browsers only guarantee `event.currentTarget` while the event listener is running. After an asynchronous wait it can be `null`; calling `.reset()` then caused the error “Cannot read properties of null (reading 'reset')”. Keeping the form element in a variable fixes that specific issue.

## 6. `database/schema.sql` — relational database definition

- `PRAGMA foreign_keys = ON`: asks SQLite to enforce foreign-key relationships for this connection.
- `CREATE TABLE IF NOT EXISTS`: creates a table only if it does not already exist.
- `INTEGER PRIMARY KEY AUTOINCREMENT`: creates a generated unique row ID.
- `NOT NULL`: requires a value.
- `UNIQUE`: prevents duplicate values.
- `DEFAULT`: supplies a value when an insert does not specify one.
- `CHECK`: restricts permitted values (for example, role must be player/admin).
- `FOREIGN KEY`: links a child row to a parent row.
- `ON DELETE CASCADE`: deletes dependent child rows when the parent is deleted.
- `ON DELETE RESTRICT`: prevents deleting a parent while protected child records still refer to it.
- `UNIQUE(attempt_id, question_id)`: prevents a player recording two answers to the same question in one attempt.
- `CREATE INDEX`: adds an index to speed up common lookups and sorting. Indexes improve reads but use storage and add some write overhead.

The six tables are users, categories, questions, answer_options, quiz_attempts and attempt_answers. The SQL file documents the relational design; the running Flask app currently creates tables from the SQLAlchemy model definitions via `db.create_all()`.

## 7. `tests/test_app.py` — automated tests

- `pytest` is the test framework.
- `from app import ...` imports the app factory, database and model classes that the tests need.
- `@pytest.fixture()` marks `client()` as setup shared by tests.
- `create_app({...})` creates a test-specific Flask app using a temporary in-memory SQLite database and test secret.
- `app.test_client()` simulates HTTP requests without opening a real browser or network server.
- `app.app_context()` makes Flask's database configuration available while test setup runs.
- `db.drop_all()` and `db.create_all()` reset and recreate the test tables so tests start with predictable data.
- The fixture inserts a Geography category, one sample question and two answer options, then `yield client` gives the test its client.
- `register_and_login` is a helper to avoid repeating the registration request.
- `create_admin_and_login` creates an admin test user with a hashed password and signs in.
- Each `test_...` function checks one expected behaviour.
- `assert` makes a test fail if the actual result differs from the expected result.
- Status 201 means created; 200 means successful; 400 means invalid request; 401 means authentication failed; 403 means authenticated but not authorised; 404 means not found; 409 means conflict with current data/state.

The tests cover registration, duplicate prevention, hidden answer keys, admin access control, question creation/validation, quiz scoring, ownership, suspension and category integrity. They test backend behaviour; they do not replace manual browser, accessibility, performance or security testing.

## 8. `requirements.txt` — Python dependencies

Each line specifies a package and an allowed version range:

- `Flask`: web framework and routing.
- `Flask-SQLAlchemy`: SQLAlchemy integration for Flask.
- `Flask-Login`: user session/login management.
- `python-dotenv`: loads local environment variables from `.env`.
- `pytest`: automated test runner.

The version bounds permit compatible updates while avoiding a major version outside the range.

## 9. `.env.example` — configuration template

- `SECRET_KEY`: placeholder for a unique random secret used to sign sessions.
- `DATABASE_URL`: database connection string; the default points to SQLite.
- `FLASK_DEBUG`: controls development debug mode in this project.
- `FLASK_ENV`: indicates development/production configuration in the app's secret check.
- `SESSION_COOKIE_SECURE`: should be true when the app is served over HTTPS.

Copy this template to a local file named `.env`, replace the secret, and never commit the real `.env`.

## 10. `.gitignore` — files Git should not track

- `venv/` and `.venv/`: local Python virtual environments; they can be recreated from requirements.
- `__pycache__/`, `*.py[cod]`: generated Python bytecode.
- `.pytest_cache/`, coverage folders/files: generated test artefacts.
- `.env`: private local configuration and secrets.
- Local database patterns: local data files that should not normally be committed.
- `.DS_Store`: macOS Finder metadata.

## 11. `.github/workflows/tests.yml` — continuous integration

- `name`: the workflow's display name in GitHub Actions.
- `on.push.branches: [main]`: run when code is pushed to main.
- `on.pull_request.branches: [main]`: also run for pull requests targeting main.
- `jobs.test`: defines the test job.
- `runs-on: ubuntu-latest`: uses a hosted Ubuntu runner.
- `actions/checkout@v4`: checks out the repository code.
- `actions/setup-python@v5`: installs the selected Python version (3.12).
- `pip install -r requirements.txt`: installs project dependencies on the runner.
- `python -m pytest -q`: executes the test suite in quiet mode. A failing test makes the workflow fail.

## 12. `bruno/` — API request collection

The Bruno collection stores reusable HTTP requests for the API. Each request specifies an HTTP method, endpoint and (where required) JSON body. The local environment stores the base URL and values such as IDs used between requests. Use it to test the Flask API directly and inspect status codes and JSON responses without relying on the page's JavaScript.

## 13. `docs/` — assessment and evidence material

- `D3_IMPLEMENTATION_AND_EVALUATION.md`: describes the implementation, architecture, D2 traceability and evaluation. Any manual test claims, measurements or screenshots must be added only after the team actually performs them.
- `TEST_EVIDENCE.md`: register for recording test steps, expected/actual outcomes, pass/fail, tester, date and evidence.
- `TEAM_CONTRIBUTIONS.md`: proposed team allocation and space to record each member's real work/commits.
- `DEMO_SCRIPT.md`: suggested structure for the D3 demonstration video.
- `AI_USAGE.md` at repository root: records AI assistance and reminds the team to review and verify generated work.

## 14. Suggested learning order

1. Read this overview and the HTML IDs in `templates/index.html`.
2. Follow one login request from `static/app.js` to `/auth/login` in `app.py`.
3. Read the User model and the `users` table in `database/schema.sql`.
4. Follow a quiz from `POST /attempts` through answer submission to scoring.
5. Read the tests that exercise the same flow.
6. Explore the CSS after you understand the page structure.
7. Use Bruno to send the same API requests manually.

When explaining the project, describe the actual request/response flow and why validation, authentication, ownership checks and server-side scoring are important. Do not claim manual tests or deployment work that has not been carried out.

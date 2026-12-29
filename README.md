# General Knowledge Quiz Game

A web-based multiple-choice General Knowledge Quiz Game being implemented for the CMP5387 D3 stage.

## D2 functional scope

The application is being built against the D2 project requirements:

- Player registration and secure login
- Quiz categories (for example Geography, Sports, History and Science)
- Multiple-choice questions with difficulty levels
- Server-side answer checking and automatic score calculation
- Results and previous quiz attempts
- A leaderboard
- Administrator management of questions, answer options, categories and user accounts

The database uses the six D2 core entities: `users`, `categories`, `questions`, `answer_options`, `quiz_attempts` and `attempt_answers`.

## Technology

The current implementation uses Python, Flask, Flask-SQLAlchemy, Flask-Login, SQLite, HTML, CSS and JavaScript. These implementation choices should be checked against the final agreed D2 design before submission.

## Run locally

Requires Python 3.10 or newer.

1. Clone the repository.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell: .venv\\Scripts\\Activate.ps1
   # macOS/Linux: source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and set `SECRET_KEY` to a long random value. Do not commit `.env`.
5. Initialise the database and create an administrator:

   ```bash
   flask --app app init-db
   flask --app app create-admin
   flask --app app seed-demo-data
   flask --app app check-quiz-data
   ```

   The seed command is safe to run again: it creates any missing demo categories/questions and repairs built-in demo questions that have lost their answer options or were archived. It does not replace answer options for questions that already have quiz history.

   If the player page has no playable categories, run `flask --app app check-quiz-data` from the project folder with the project virtual environment activated. It reports the database file, each category and its number of playable questions. Then run `flask --app app seed-demo-data` and refresh the browser.

6. Start the development server:

   ```bash
   python app.py
   ```

7. Open http://127.0.0.1:5000.

The seed command adds 20 example questions across Geography, Sports, History and Science so the team can try the quiz straight away. The administrator dashboard is available after signing in with an administrator account. It supports adding and editing categories and questions, viewing the protected answer key, archiving questions, suspending/restoring/deleting player accounts and reviewing quiz attempts. Players see only the player area; correct answers remain hidden from player-facing endpoints.

## API overview

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/auth/register` | Public | Register a player |
| POST | `/auth/login` | Public | Log in |
| POST | `/auth/logout` | Player | Log out |
| GET | `/auth/me` | Player | Current account |
| GET | `/categories` | Public | List categories |
| POST/PATCH/DELETE | `/categories` and `/categories/{id}` | Admin | Manage categories |
| GET | `/questions` | Public | List active questions and options |
| GET | `/questions/{id}` | Public | Retrieve one question |
| POST/PATCH/DELETE | `/questions` and `/questions/{id}` | Admin | Manage questions |
| POST | `/attempts` | Player | Start an attempt |
| POST | `/attempts/{id}/answers` | Attempt owner | Record an answer |
| POST | `/attempts/{id}/submit` | Attempt owner | Finish and calculate score |
| GET | `/attempts/{id}/result` | Attempt owner | Retrieve result |
| GET | `/attempts` | Player | Previous attempts |
| GET | `/leaderboard` | Public | Top player scores |
| GET | `/admin/questions` | Admin | View question bank and protected answer key |
| GET/PATCH/DELETE | `/admin/users` and `/admin/users/{id}` | Admin | View and manage users |
| GET | `/admin/attempts` | Admin | View player results |

Correct-answer flags are not included in public question responses. Scores are calculated by the backend, and players can only access their own attempts.

## Tests

Run the automated tests:

```bash
pytest -q
```

GitHub Actions runs this test suite on pushes to `main` and pull requests.

## Learn the code

- [Beginner-friendly file-by-file code walkthrough](docs/CODE_WALKTHROUGH.md) — explains the architecture, backend routes, JavaScript, HTML, CSS, database, tests and GitHub Actions.

## Project documentation and evidence

- [D3 implementation and evaluation report draft](docs/D3_IMPLEMENTATION_AND_EVALUATION.md)
- [Manual test evidence register](docs/TEST_EVIDENCE.md)
- [Team contribution record](docs/TEAM_CONTRIBUTIONS.md)
- [D3 video run sheet](docs/DEMO_SCRIPT.md)
- [AI-use acknowledgement](AI_USAGE.md)
- [D3 submission readiness checklist](docs/SUBMISSION_READINESS.md)
- [Bruno API collection](bruno/Quiz-Game/)

The report and evidence templates contain placeholders where the team must add genuine results, screenshots, student IDs, dates and individual contribution records.

## Team workflow

Use one branch per contributor, make focused commits, and open pull requests into `main`. Review and test changes before merging. Keep the implementation, database, test evidence and D3 demonstration aligned.

## Current implementation status

This is an in-progress implementation. GitHub Actions runs the automated pytest suite. The team must still perform and record manual browser, Bruno API, security, usability, reliability and performance tests. Do not claim a manual test passed until a team member has run it and captured evidence.

## Submission preparation

- [ ] Complete source code and client-side artefacts
- [ ] Database creation/initialisation scripts
- [ ] Automated tests and Bruno test evidence
- [ ] Verified README and reproducible setup
- [ ] Evaluation against D2 requirements and design
- [ ] Video demonstration and individual contribution evidence
- [ ] AI-use acknowledgement where applicable

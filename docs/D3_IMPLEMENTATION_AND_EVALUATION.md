# D3 Implementation and Evaluation Report

> **Working report draft.** Replace every square-bracket placeholder with evidence from the actual group build and demonstration. Do not submit unverified claims or invented results.

## 1. Project overview

The project is a browser-based General Knowledge Quiz Game. The implementation is intended to satisfy the D2 scope: player registration and login, category selection, multiple-choice questions, automatic marking, quiz results, previous attempts, a leaderboard, and administrator management.

The implementation currently uses Python, Flask, Flask-SQLAlchemy, Flask-Login, SQLite, HTML, CSS and JavaScript. Confirm that this stack is consistent with the final D2 design and record any approved changes.

## 2. Requirements-to-implementation traceability

| D2 requirement | Implementation location | Verification evidence to capture |
|---|---|---|
| Register player | `POST /auth/register`, login/register page | Successful registration; duplicate email/username rejected |
| Authenticate player | `POST /auth/login`, Flask-Login | Correct login and invalid login screenshots |
| Browse categories | `GET /categories`, category selector | Category list in browser |
| Answer MCQs | `POST /attempts`, `POST /attempts/{id}/answers` | Complete a quiz with selected options |
| Automatic scoring | `POST /attempts/{id}/submit` | Compare submitted answers with displayed score |
| View previous attempts | `GET /attempts` | Signed-in user's history |
| Leaderboard | `GET /leaderboard` | Leaderboard after at least two test accounts complete quizzes |
| Admin question management | `/admin/questions`, `POST/PATCH/DELETE /questions` | Admin add/edit/archive evidence |
| Admin category management | `POST/PATCH/DELETE /categories` | Admin category management evidence |
| Admin user management | `/admin/users` | Suspend/restore/delete evidence |
| Admin attempt review | `GET /admin/attempts` | Admin results view |

## 3. System design

### Architecture

The browser client sends JSON requests to the Flask application. Flask routes validate input, apply authentication/authorisation rules, call SQLAlchemy models, and return JSON responses. SQLite stores the six core D2 entities. The backend calculates scores; the browser never decides whether an answer is correct.

### Data model

- **users** — account identity, password hash, role, suspension status and creation date.
- **categories** — quiz topic names and descriptions.
- **questions** — question text, category, difficulty and active/archive state.
- **answer_options** — possible answers and the correct-answer flag.
- **quiz_attempts** — player, category, score, question total and timestamps.
- **attempt_answers** — selected option and server-recorded correctness for each question in an attempt.

The authoritative schema is `database/schema.sql`. Compare it with the ORM models in `app.py` before final submission.

### Security controls implemented

- Passwords are stored as Werkzeug password hashes, not plaintext.
- Admin routes require an authenticated account with the admin role.
- Public question responses omit correct-answer flags.
- Scores are calculated on the server.
- A player can retrieve or submit answers only for their own attempt.
- The backend checks that a selected option belongs to the submitted question.
- Duplicate answers to the same question in one attempt are rejected.
- Questions with historical answers are archived rather than destructively removed.

Before deployment, set a strong random `SECRET_KEY`, use HTTPS, set secure cookie configuration for the deployment environment, and review the application using the institution's security checklist.

## 4. Implementation and demonstration evidence

Add genuine screenshots with captions and dates. The automated CI result above is verified for the recorded commit; the manual evidence items below still need to be produced by the group. Recommended evidence:
1. Registration page and successful account creation.
2. Login and invalid-login handling.
3. Category selection and quiz question.
4. Quiz completion and calculated result.
5. Previous attempt history.
6. Leaderboard with more than one player.
7. Admin dashboard showing question and category management.
8. Admin user suspension/restoration.
9. Database tables populated with test data.
10. GitHub Actions test run showing the commit SHA and successful result.

For each screenshot, explain which requirement it demonstrates. Do not include real passwords, private student information, or production user data.

## 5. Test strategy and results

Automated tests are in `tests/test_app.py` and are run by GitHub Actions using `python -m pytest -q`. Record the latest successful workflow link and commit SHA here:

- Workflow URL: https://github.com/fatima-z247/Quiz-Game/actions/runs/51830370561
- Commit tested: `ba768d004c4625d1f89f792325b4ddf5fc004333`
- Automated result: **14 passed** (GitHub Actions, Python 3.12, `python -m pytest -q`).
- Scope: automated application tests in `tests/test_app.py`. This is not a substitute for manual browser, Bruno, performance or usability evidence.

Manual tests must be performed by the team. Use `docs/TEST_EVIDENCE.md` and the Bruno requests in `bruno/`. Cover happy paths, invalid input, access control, database integrity, browser usability, reliability and performance. Include expected result, actual result, tester, date, and evidence filename for every test.

## 6. Engineering evaluation

Evaluate the delivered implementation against the original D2 design and requirements rather than simply describing features.

Discuss:
- What requirements are fully implemented, partly implemented or not implemented.
- Any differences between D2 design and D3 implementation, and why they were necessary.
- Database integrity and how historical quiz records are protected.
- Security strengths and remaining risks.
- Usability findings from actual users.
- Performance observations from repeatable tests.
- Reliability findings from invalid input, interrupted requests and restart tests.
- Limitations and a prioritised improvement plan.

Do not invent performance numbers, user feedback or test outcomes. Include the measurement method and environment for any quantitative result.

## 7. Conclusion

[Summarise the demonstrated outcomes, evidence-backed evaluation, limitations and next steps.]

## 8. References

[Add the course brief, D2 design documentation, technical documentation and any external sources actually used, following the required referencing style.]

## Appendix A — AI-use acknowledgement

AI assistance was used to support code drafting, debugging, test planning and documentation. The group must identify which generated suggestions were retained, changed or rejected; independently run and understand the software; verify security and correctness; and follow the institution's academic integrity and disclosure rules. AI-generated material is not evidence that a feature works. The group remains responsible for all submitted code, analysis and claims.

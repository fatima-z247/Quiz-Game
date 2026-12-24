# General Knowledge Quiz Game

A team-built General Knowledge Quiz Game for the D3 implementation and evaluation stage.

## Project status

This repository is the shared project workspace. The implementation must be checked against the approved D2 design documentation before submission. Do not describe a feature as complete until it has been implemented and tested.

## D2-aligned functional scope

- User registration and login
- Quiz categories and multiple-choice questions
- Server-side answer checking and automatic scoring
- Quiz results and previous-attempt history
- Leaderboard
- Administrative management of users, categories, questions, answer options and scores

## Planned data model

The core relational entities are `users`, `categories`, `questions`, `answer_options`, `quiz_attempts` and `attempt_answers`. Keep the implementation and database relationships consistent with the approved D2 ERD and data dictionary.

## Suggested development setup

The technology choices below are proposals and must be confirmed against the team's D2 design and assessment requirements:

- Python 3
- Flask
- SQLite for local development
- SQLAlchemy
- HTML, CSS and JavaScript
- pytest for automated tests

## Run locally

Once the application files and dependencies have been added:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Follow the setup instructions in the final version of this README after the database, configuration and frontend are implemented.

## Team workflow

1. Create a separate branch for each contributor's task.
2. Commit small, meaningful changes.
3. Open pull requests into `main`.
4. Review and test changes before merging.
5. Keep the D2 design, implementation, test evidence and D3 demonstration consistent.

## Submission checklist

- [ ] Complete source code and client-side artefacts
- [ ] Database creation/initialisation scripts
- [ ] Automated and manual test evidence
- [ ] README with verified installation and run instructions
- [ ] Evaluation against the D2 requirements and design
- [ ] Video demonstration and individual contribution evidence
- [ ] AI-use acknowledgement where applicable

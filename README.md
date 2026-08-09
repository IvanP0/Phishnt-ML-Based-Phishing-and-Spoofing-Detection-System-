# BN304---CYBER-GUARD-SOLUTIONS-
Ivan Pogozhev – System Architecture Lead
Owns nearly the entire src/ backend:

src/ingestion/ — validators only (parsing UI-facing parts may overlap with Gyanendra depending on final contract)
src/preprocessing/ — full ownership
src/feature_engineering/ — full ownership
src/threat_intelligence/ — full ownership
src/classification/ — full ownership
src/risk_scoring/ — full ownership
src/result_store/ — full ownership (schema/writes; Gyanendra reads from it)
src/pipeline.py — orchestration, full ownership
docs/architecture/ — diagrams and design docs
scripts/setup_ec2.sh — AWS provisioning
requirements.txt, .env.example — dependency and config management

Gyanendra Bhatt – Dashboard and Interface Development Lead

src/ingestion/email_parser.py and the actual email-submission UI — front-end side of Module 1 (raw parsing logic may still be yours; his part is the interface that hands off to your parser)
src/dashboard/ — full ownership (app.py, views/, components/)
tests/test_integration.py — his end-to-end tests, run against your modules
scripts/run_dashboard.sh — Streamlit launch script

Harkirat Kaur – Planning, QA, and Stakeholder Communication Lead

tests/ — defines test criteria and reviews test coverage across test_preprocessing.py, test_feature_engineering.py, test_classification.py, test_risk_scoring.py (doesn't necessarily write the tests, but sets acceptance criteria and runs peer review on them)
No direct code ownership — her role is process/quality oversight across the whole repo, not a specific folder

Guilherme Silva – Project Manager and Delivery Lead

No code ownership — manages the project outside the repo (Gantt chart, RACI, milestones)
May touch README.md to keep setup/status instructions current, or a CHANGELOG.md if you want one

Arjunn Ramachandran – Budget and Documentation Lead

docs/design_section_bn304.md and other documentation files — compiling/formatting content that others (mainly you) produce
No source code ownership

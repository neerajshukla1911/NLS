PYTHON ?= python3.10
VENV ?= $(CURDIR)/backend/venv
ALEMBIC ?= $(VENV)/bin/alembic
MESSAGE ?= describe_change
REVISION ?= -1

.PHONY: db-up db-down db-migrate db-stamp db-current db-downgrade db-revision backend-install backend-run frontend-install frontend-run

db-up:
	docker compose up -d db

db-down:
	docker compose down

db-migrate:
	$(ALEMBIC) -c backend/alembic.ini upgrade head

db-stamp:
	$(ALEMBIC) -c backend/alembic.ini stamp head

db-current:
	$(ALEMBIC) -c backend/alembic.ini current

db-downgrade:
	$(ALEMBIC) -c backend/alembic.ini downgrade $(REVISION)

db-revision:
	$(ALEMBIC) -c backend/alembic.ini revision --autogenerate -m "$(MESSAGE)"

backend-install:
	$(PYTHON) -m venv $(VENV)
	. $(VENV)/bin/activate && pip install --upgrade pip && pip install -r backend/requirements.txt

backend-run:
	. $(VENV)/bin/activate && cd backend && uvicorn app.main:app --reload

frontend-install:
	cd frontend && npm install

frontend-run:
	cd frontend && npm run dev

# Postharvest Storage Assistant

[![CI](https://github.com/rahul-bhave/group36_conversational_ai_Postharvest-storage-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/rahul-bhave/group36_conversational_ai_Postharvest-storage-assistant/actions/workflows/ci.yml)
[![CD](https://github.com/rahul-bhave/group36_conversational_ai_Postharvest-storage-assistant/actions/workflows/cd.yml/badge.svg)](https://github.com/rahul-bhave/group36_conversational_ai_Postharvest-storage-assistant/actions/workflows/cd.yml)

Conversational AI (S1-26_AIMLCZG521) - Assignment 1, Phase I. Group 36, Appendix A project 36:
*build a storage checklist from a sample guide based on the crop, storage type, and planned duration.*

A task-oriented, multi-turn assistant built **without any LLM or pretrained model**; the only learned component is trained locally in about 0.1 s:

| Layer | Technique |
|---|---|
| Intent classification | TF-IDF (word + character n-grams) + logistic regression (scikit-learn), plus a yes/no rule layer |
| Entity extraction | Gazetteer + regex + RapidFuzz typo matching + a deterministic duration and moisture parser |
| Dialogue management | Frame-based slot filling on a finite-state machine, state persisted in SQLite |
| Knowledge | A synthetic sample storage guide (JSON): limits per crop and storage type, checklist steps, Q&A retrieved with TF-IDF and cited by id |
| Backend | Guide service (feasibility check, alternatives, checklist assembly) and a SQLite checklist store |
| Response generation | Templates; every checklist step is copied from the guide and shown with its guide id |
| Interfaces | Terminal chat, FastAPI JSON API, minimal browser page |

All data is synthetic and simplified for demonstration; it is not agronomic advice. No credentials, no external calls, CPU only.

## Team (Group 36)

| Member | BITS ID | Module |
|---|---|---|
| Rahul Bhave | 2025AA05399 | Foundation, intent classification, guide question retrieval, evaluation, CI/CD |
| Tanmay Nemade | 2025AA05004 | Entity extraction, duration and moisture validation |
| Mayank Jain | 2025AA05863 | Sample guide service, checklist store, response templates, CLI and HTTP API |
| Ganesh G | 2025AA05882 | Dialogue state, policy and persistence, scenario suite |

## Setup

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt                        # exact tested versions: requirements.lock.txt
```

Developed and tested with Python 3.13; CI also runs 3.11 and 3.12. No configuration is required
(`.env.example` lists the optional settings).

## Run

```bash
# Terminal chat. --debug prints intent, entities and the policy trace for each turn.
python -m app.interfaces.cli --debug

# HTTP API + browser page at http://localhost:8000
uvicorn app.interfaces.api:app --port 8000
curl -X POST localhost:8000/chat -H "Content-Type: application/json" \
     -d '{"session_id": "demo-1", "message": "Store onions in a ventilated shed for 4 months"}'
```

For screenshots and the video, freeze the clock so everyone sees the same inspection dates:

```bash
export ASSISTANT_TODAY=2026-12-01        # Windows PowerShell: $env:ASSISTANT_TODAY="2026-12-01"
```

Useful demo data: crops wheat, rice, maize, chickpea, potato, onion, tomato, apple; storage types
jute bags in a warehouse, hermetic bags, metal silo, cold storage, ventilated shed.
Plans the guide refuses: potatoes in hermetic bags (unsuitable), tomatoes in cold storage for 2 months (too long).

## Test and evaluate

```bash
pytest -v                          # 27 tests pass, 1 expected failure documenting a known defect
python -m scripts.run_transcripts  # rewrites docs/transcripts/*.md (5 use cases + 3 negative cases)
python -m scripts.evaluate         # rewrites docs/evaluation_results.md
python -m scripts.quality_gate     # fails if a report objective is missed
```

## CI/CD (GitHub Actions)

| Workflow | Trigger | What it does |
|---|---|---|
| `.github/workflows/ci.yml` | every push to `main`, every pull request | Tests on Python 3.11, 3.12 and 3.13; replays the 8 scripted conversations; runs the evaluation and fails if a report objective is missed (`scripts/quality_gate.py`); starts the API and builds a checklist over HTTP (`scripts/smoke_api.py`) |
| `.github/workflows/cd.yml` | push to `main`, tags `assignment-*` / `v*` | Re-runs the tests, builds the container image, smoke-tests the running container and keeps the tested image as a workflow artifact. For a tag it also creates a GitHub Release with a source archive |

Run the API in a container:

```bash
docker build -t storage-assistant . && docker run --rm -p 8000:8000 storage-assistant
```

## Repository layout

```
app/
  config.py                  settings, thresholds, frozen-clock switch
  nlu/preprocess.py          text normalisation
  nlu/intent_classifier.py   rule layer + TF-IDF / logistic regression classifier
  nlu/entities.py            crop, storage type, option choice extraction
  nlu/durations.py           duration and moisture parser with validation
  dialogue/state.py          DialogueState dataclass and stages
  dialogue/manager.py        policy: label resolution, slot filling, guide check, checklist build
  dialogue/store.py          session persistence (SQLite)
  services/guide.py          sample guide: limits, alternatives, checklist items
  services/checklists.py     checklist store (atomic create / replace / discard)
  services/faq.py            retrieval over the guide's questions and answers
  nlg/templates.py           every sentence the assistant can say
  interfaces/cli.py, api.py  terminal chat and FastAPI app
data/                        synthetic sample guide, vocabulary, Q&A, intent and entity data
scripts/                     scenarios, transcript generator, evaluation, quality gate, API smoke test
.github/workflows/           CI and CD pipelines
Dockerfile                   API container image
tests/                       scenario tests (T1-T15) and one unit-test file per module
docs/                        transcripts and evaluation results
```

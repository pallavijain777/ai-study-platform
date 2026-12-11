# Agent Learn: AI-Powered EdTech Platform
### _Multi-agent learning system built with Python, LangGraph, Claude and React_

![Agent Learn: tutor, documents, quiz, mind map, notes and web agents](docs/banner.svg)

[![Tests](https://github.com/pallavijain777/ai-study-platform/actions/workflows/tests.yml/badge.svg)](https://github.com/pallavijain777/ai-study-platform/actions/workflows/tests.yml)

**Live demo: [agentlearn.pallavijain.com](https://agentlearn.pallavijain.com)** (one click, no sign-up)

Turn any document into a course that adapts to the learner. A team of AI agents teaches the material, tests each learner, and gives them more practice on what they got wrong.

## What it does

- **Course from one upload.** Add a PDF, Word file, text file or photo of a page. The agents write notes, flashcards, a mind map and a first quiz. Long documents are read in parts, so the course covers all of the text, up to 250,000 characters.
- **Adaptive quizzes.** Each practice quiz targets the learner's weakest topics at a suitable difficulty, and explains every answer. Questions come from the uploaded material, and the app says so when a topic isn't covered by it.
- **Live agent view.** See which agent takes a question, each step it runs and how long it takes.
- **Progress dashboard.** Mastery by topic, score trend and what to study next.
- **Answers with sources.** The documents agent answers from uploaded material and cites the passages it used.
- **One-click demo.** Visitors get a private copy of two sample courses without signing up: security training built from a company policy, and school biology.
- **Spending limit.** A daily AI budget ($3 by default) and per-user limits pause AI features before costs run away. When several visitors use the AI at once, calls wait for a turn.

## Run it on Windows

You need Python 3.10 or newer and Node.js 20.19 or newer.

1. Double-click `start.bat`. The first run installs everything, then your browser opens.
2. To turn on live AI, put your Anthropic API key after `ANTHROPIC_API_KEY=` in `.env` and start it again.

Without a key, the sample courses, their quizzes and the progress page still work.

## How it works

```
React app ── HTTP, streamed steps and text ── Flask API ── LangGraph ── Claude
                                                 │          router ─┬─ tutor
                                                 │                  ├─ documents (BM25 search)
                                             SQLite or              ├─ quiz
                                             Postgres               ├─ mind map
                                                                    ├─ notes
                                                                    └─ web (optional)
```

| Folder | Contents |
| --- | --- |
| `agent_learn_api/utils/agents.py` | The LangGraph router and agents |
| `agent_learn_api/utils/study.py` | Quiz generation, mastery scores and adaptive selection |
| `agent_learn_api/utils/ai.py` | The only path to Claude, with budget and usage limits |
| `agent_learn_api/routes/` | API routes |
| `agent_learn_api/samples/` | The two sample courses |
| `agent-learn-ui/src/` | React app |
| `tests/` | Tests that run against a simulated Anthropic API |

## Develop

```
.venv\Scripts\python -m agent_learn_api.app     # API on port 5000
cd agent-learn-ui && npm run dev                # UI on port 3200, reloads as you edit
.venv\Scripts\python -m pytest tests            # needs: pip install pytest
```

GitHub runs the same tests and builds the UI and the Docker image on every push to main and every pull request (`.github/workflows/tests.yml`).

All settings are described in `.env.example`. The model is set by `AI_MODEL` (default `claude-sonnet-5-5`); every call uses structured outputs where a fixed shape is needed, streams chat answers, and opts in to server-side fallbacks on models that support them. In production, set `SECRET_KEY` and `DATABASE_URL`, and run a single process, because the spending limit is tracked in memory.

## Hosting

It runs on Azure Container Apps as one container (the Flask API also serves the built React app), scaling to zero when idle, with Postgres on Neon. `Dockerfile` builds the image; `infra/deploy/azure_deploy.ps1` deploys it from settings in a git-ignored `.env.deploy` (`AZURE_SUBSCRIPTION_ID`, `DATABASE_URL`, `SECRET_KEY`, `ANTHROPIC_API_KEY`). Keep it at one copy, because the spending limit is tracked in memory.

```
docker build -t ghcr.io/<you>/agent-learn:<tag> . && docker push ghcr.io/<you>/agent-learn:<tag>
powershell -File infra/deploy/azure_deploy.ps1 -Tag <tag> -Check   # validate only
powershell -File infra/deploy/azure_deploy.ps1 -Tag <tag>
```

Built by [Pallavi Jain](https://pallavijain.com), AI Architect & Engineer.

# Agent Learn: AI-Powered EdTech Platform
### _Multi-agent learning system built with Python, LangGraph, Claude and React_

![Agent Learn: tutor, documents, quiz, mind map, notes and web agents](docs/banner.svg)

Turn any document into a course that adapts to the learner. A team of AI agents teaches the material, tests each learner, and gives them more practice on what they got wrong.

## What it does

- **Course from one upload.** Add a PDF, Word file, text file or photo of a page. The agents write notes, flashcards, a mind map and a first quiz.
- **Adaptive quizzes.** Each practice quiz targets the learner's weakest topics at a suitable difficulty, and explains every answer.
- **Live agent view.** See which agent takes a question, each step it runs and how long it takes.
- **Progress dashboard.** Mastery by topic, score trend and what to study next.
- **Answers with sources.** The documents agent answers from uploaded material and cites the passages it used.
- **One-click demo.** Visitors get a private copy of a sample course without signing up.
- **Spending limit.** A daily AI budget and per-user limits pause AI features before costs run away.

## Run it on Windows

You need Python 3.10 or newer and Node.js 20.19 or newer.

1. Double-click `start.bat`. The first run installs everything, then your browser opens.
2. To turn on live AI, put your Anthropic API key after `ANTHROPIC_API_KEY=` in `.env` and start it again.

Without a key, the sample course, its quizzes and the progress page still work.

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
| `agent-learn-ui/src/` | React app |
| `tests/` | Tests that run against a simulated Anthropic API |

## Develop

```
.venv\Scripts\python -m agent_learn_api.app     # API on port 5000
cd agent-learn-ui && npm run dev                # UI on port 3200, reloads as you edit
.venv\Scripts\python -m pytest tests            # needs: pip install pytest
```

All settings are described in `.env.example`. The model is set by `AI_MODEL` (default `claude-sonnet-5-5`); every call uses structured outputs where a fixed shape is needed, streams chat answers, and opts in to server-side fallbacks on models that support them. In production, set `SECRET_KEY` and `DATABASE_URL`, and run a single process, because the spending limit is tracked in memory.

Built by [Pallavi Jain](https://pallavijain.com), AI Architect & Engineer.

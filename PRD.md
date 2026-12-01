# PRD: Gin Support Assistant

30 Nov 2026 · Sarang KP · Draft v0.1

## Summary and goal

An unofficial assistant that answers developer questions about the Gin web framework, with source links. Version 1 runs fully on a laptop with Docker, and moves to AWS later without a rewrite.

**Goal:** show that I can build, measure and ship an AI product end to end using Go, Python, agentic RAG and AWS. I also want to learn the system and understand the code well enough to explain it.

**Version 1 is done when:**

- One command starts the whole system locally.
- A user can ask a question in a web page and see a streamed answer with sources.
- An evaluation script reports accuracy, speed and token use.

## Problem, users and scope

Gin answers are spread across docs, issues and release notes, so developers must search several places. Whether the assistant saves them time is an assumption to test.

| User | Need |
| --- | --- |
| Developer using Gin | A likely fix or explanation, with links to check it |
| Recruiter or engineer reviewing the project | Try it quickly and see how it works |
| Me (operator) | Sync data, see errors and token use, run evaluation |

| In version 1 | Not in version 1 |
| --- | --- |
| Gin docs, README, releases and latest few hundred issues | Other repositories |
| Web search when indexed data has no answer | Posting anything to GitHub |
| Draft bug report the user can copy | Login and user accounts |
| Local web page with trace panel | WhatsApp channel |
| Manual and scheduled-ready data sync | AWS deployment (planned later) |
| Evaluation script | Training or fine-tuning a model |

## Features and acceptance criteria

P0 is needed for a working demo; P1 follows once P0 passes.

| ID | Feature | Done when | Priority |
| --- | --- | --- | --- |
| F1 | Data sync | Docs, releases and issues are indexed; a re-run updates only changed items | P0 |
| F2 | Answers from docs and issues | Every factual answer shows at least one working source link | P0 |
| F3 | Say when unsure | With no good source, it says so instead of guessing | P0 |
| F4 | Go gateway | Validates input, limits requests, streams the reply | P0 |
| F5 | Web chat | Sample questions, streamed answer, sources, unofficial label | P0 |
| F6 | Evaluation | One command produces a report on the held-out issues | P0 |
| F7 | Live issue status | Shows current open or closed state of a matched issue | P1 |
| F8 | Web search fallback | Used only when indexed results are weak; result is marked as web | P1 |
| F9 | Trace panel | Shows chunks, tool calls, time and tokens per answer | P1 |
| F10 | Bug report draft | Produces copyable text only after the user agrees | P1 |

## Local architecture and data

Docker Compose runs the gateway, agent, sync job and both databases. Model, search and GitHub calls go to outside APIs, so internet is needed.

```mermaid
flowchart LR
    web["Web page<br/>chat and trace"] --> gw["Go gateway<br/>limits, streaming"]
    gw --> agent["Python agent<br/>FastAPI, LangGraph"]
    gw --> ddb[("DynamoDB Local<br/>limits, counters")]
    agent --> mongo[("MongoDB local<br/>chunks and vectors")]
    agent --> gemini["Gemini API<br/>answers, embeddings"]
    agent --> tavily["Tavily<br/>web search fallback"]
    agent --> github["GitHub<br/>docs and issues"]
    sync["Sync job<br/>chunk and embed"] --> mongo
    sync --> github
    sync --> gemini
```

| Part | Choice | Why |
| --- | --- | --- |
| Gateway | Go with the standard `net/http` library | Small, and teaches core Go |
| Agent | Python, FastAPI, LangGraph | Tool choice and confirmation steps |
| Python tooling | uv | One tool for packages and the virtual environment |
| Vector store | [MongoDB Atlas Local](https://hub.docker.com/r/mongodb/mongodb-atlas-local) | Vector search on a laptop, same queries later in Atlas |
| Counters | DynamoDB Local | Same interface as DynamoDB later |
| Models | `gemini-embedding-2` and `gemini-3.8-flash`, set by config | Both listed in the [free tier](https://ai.google.dev/pricing) on 30 Nov 2026 |

**Data rules**

- Sources: [gin-gonic/website](https://github.com/gin-gonic/website) docs, [gin-gonic/gin](https://github.com/gin-gonic/gin) README, releases and issues.
- Chunks follow headings; start with about 500–800 tokens and tune using evaluation.
- Each chunk stores source type, URL, title, text, embedding, content hash and update time.
- Embedding size starts at 768. Changing the model or size needs a full re-index.
- Sync skips unchanged content and removes deleted content.
- Evaluation issues, and pull request text linked to them, are never indexed.

## Storage rules

The root partition is short of space. Keep downloaded and generated files inside the `projects` folder.

1. Before installing anything, run `df -h / <projects path>` and `findmnt -T <projects path>`. If both are on the same partition, stop and tell me, because moving files there will not free space.
2. Keep code, data and caches inside the existing `uv` project folder under `<projects path>`. Git ignores `.cache`, `.tools`, `.venv`, `.tmp` and `data`.
3. Before any `uv add`, `uv sync` or `uv run`, set these in `env.sh` and source it: `UV_CACHE_DIR`, `UV_PYTHON_CACHE_DIR`, `GOPATH`, `GOMODCACHE`, `GOCACHE`, `npm_config_cache` and `XDG_CACHE_HOME` under `.cache`; `UV_PYTHON_INSTALL_DIR` and `UV_TOOL_DIR` under `.tools`; `TMPDIR` to `.tmp`. See [uv's variables](https://docs.astral.sh/uv/reference/environment/).
4. `uv init` is already done, so don't run it again. uv manages `.venv`. Add packages with `uv add`, run code with `uv run`, and don't use `pip install`. Commit `pyproject.toml` and `uv.lock`. Install tools such as Go under `.tools` where possible.
5. Use bind mounts under `data` for databases, not named Docker volumes.
6. Before pulling any image, check `docker info`. Docker's data folder must be outside the root partition. With the containerd image store, [containerd's folder must be moved separately](https://docs.docker.com/engine/daemon/).
7. Ask before any `sudo` command, system package install or Docker configuration change. Do not delete existing Docker data.
8. If something must be written to the root partition, say what and how large, then wait for approval.

## API, limits and security

The web page talks only to the Go gateway; the agent is not exposed outside the local network.

| Endpoint | Service | Purpose |
| --- | --- | --- |
| `POST /api/chat` | Gateway | Takes `session_id` and `message`; streams `status`, `token`, `sources`, `trace`, `done`, `error` events |
| `POST /api/confirm` | Gateway | Approves or rejects a pending bug report draft |
| `GET /healthz` | Both | Health check |
| `POST /agent/chat` | Agent | Internal call from the gateway |
| `POST /agent/confirm` | Agent | Internal call from the gateway |

| Limit (starting value, set by config) | Value |
| --- | --- |
| Message length | 4,000 characters |
| Requests per visitor | 10 a minute, 50 a day |
| Agent steps per question | 5 |
| Request timeout | 60 seconds |
| Web searches, all visitors | 30 a day |
| Model tokens, all visitors | Daily cap, set after measuring usage |

[Tavily's free plan](https://docs.tavily.com/documentation/api-credits) gives 1,000 credits a month and a basic search uses 1, so searches are capped and cached.

**Security and privacy**

- Keys stay in `.env`, which is never committed. The GitHub token is read-only.
- Issue and web text is untrusted. It cannot change instructions or trigger actions.
- The agent has no tool that writes to GitHub.
- The web page escapes all model output.
- Gemini free-tier content is [used to improve Google products](https://ai.google.dev/pricing). The page warns users not to paste secrets or private code.
- Logs store a hashed visitor ID, not the raw IP address.

## Evaluation and success metrics

Success is measured on 30–50 closed issues with a clear fix, plus 10 questions the assistant should not answer.

1. Pick the issues by hand and write the expected fix for each.
2. Remove them from the index.
3. Use 15 for tuning and keep the rest untouched until the final run.
4. Run the same questions on the model without retrieval, as a baseline.
5. Grade each answer by hand as correct, partly correct or wrong.

| Metric | Proposed target |
| --- | --- |
| Correct fix on test issues | At least 60%, and above the baseline |
| Useful source in the top 5 results | At least 70% |
| Cited links that open and support the answer | 100% on a manual sample of 20 |
| Out-of-scope questions declined | At least 8 of 10 |
| Time to first streamed text, 95th percentile | Under 5 seconds |
| Full answer, 95th percentile | Under 20 seconds |
| Money spent on local version | ₹0 |

These targets are guesses until the first run. The model may already know old issues, so the baseline comparison matters. Report actual results, including misses.

## Move to AWS later

The move should need new config and deployment files, with little application code change. The account dates from November 2024, so the plan relies on Always Free services and external free tiers.

**Follow from day one**

- All addresses, keys and limits come from environment variables.
- Both services are plain HTTP servers that read `PORT`.
- Services keep no state in memory; sessions and pending drafts live in MongoDB.
- Database access sits behind a small interface.

| Local | AWS version |
| --- | --- |
| Go gateway container | Lambda with a public function URL, streaming |
| Python agent container | Lambda with an IAM-protected function URL; gateway signs requests |
| MongoDB Atlas Local | [Atlas free cluster](https://mongodb.com/docs/atlas/reference/free-shared-limitations/), 512 MB |
| DynamoDB Local | DynamoDB, provisioned capacity |
| `.env` file | SSM Parameter Store, standard parameters |
| Sync job, run manually or on a schedule | GitHub Actions, daily |
| Local web page | GitHub Pages, with CORS allowed only for that site |

- [Lambda Web Adapter](https://aws.github.io/aws-lambda-web-adapter/print.html) runs HTTP apps on Lambda from zip packages, with streaming. Test the Go setup early.
- [Lambda's free tier](https://aws.amazon.com/lambda/pricing/) is 1 million requests and 400,000 GB-seconds a month. Streaming beyond its allowance is charged.
- Estimate: a 512 MB gateway and 1 GB agent, both running 20 seconds, use 30 GB-seconds per answer. That is about 13,000 answers a month.
- Before deploying: check the Python zip fits Lambda limits, set concurrency limits and log retention, and create a zero-spend budget alert.
- A budget alert does not stop charges. Lambda has no fixed IP by default, so Atlas network access needs care: use a strong, limited database user.

## Milestones, risks and open questions

The first local version is split into three full days. This is a tight plan, so unfinished or unclear work moves to the next day.

| Day | Build | "I write" (now Claude-written, see note) | Done when |
| --- | --- | --- | --- |
| 1 | Storage check, project layout on the existing uv setup, Docker Compose with MongoDB, docs sync, vector search | The chunking function | A terminal question returns an answer with a working source link |
| 2 | Pick 10 evaluation issues first, then index other issues and releases, add the LangGraph agent | The issue search tool | F1–F3 pass |
| 3 | Go gateway, streaming, in-memory limits, plain HTML page, evaluation script | Input checks in the chat handler | F4–F6 pass on the 10 issues |

> **Note (updated during Day 1):** the "I write" column originally meant Sarang would type this code himself. He's chosen instead to stay in the loop as a learner/reviewer only, without typing code. Claude now writes these parts too, still following "How we build" below — one small step at a time, explained before and after, with Sarang reviewing and explaining concepts back rather than authoring code.

**After day 3:** DynamoDB Local for limits, P1 features, the full 30–50 issue evaluation, README with demo video, then AWS.

### How we build

1. One small step at a time: one file or one function.
2. Before writing code, explain what it does, why it is needed and where it fits. Wait for my go-ahead.
3. Keep each change small enough for me to read. Explain the syntax that is new in it, in simple words.
4. The "I write" parts are now written by Claude too (Sarang stays in the loop as learner/reviewer, not typing code). Still give the inputs, outputs and a test for these parts up front, then walk through the written code the same as any other step.
5. Run and test after each step. Break one thing on purpose so I can read the error.
6. Ask me to explain the step in my own words. Correct me, then wait for "next".
7. Commit after each step. I record what I learnt in `NOTES.md`.

| Risk | Response |
| --- | --- |
| Free model limits or model names change | Keep model choice in config; add retry with backoff |
| First embedding run hits rate limits | Send small batches and resume where it stopped |
| Wrong or made-up answers | Require sources, decline weak matches, test with evaluation |
| Prompt injection from issue text | No write tools; treat retrieved text as data |
| Too few clear closed issues | Start with 30 and record how they were chosen |
| Scope grows | Finish P0 before starting P1 |

**Open questions**

- [ ] How many issues to index at first: 200 or 500?
- [ ] Is Ollama needed as an offline model option?
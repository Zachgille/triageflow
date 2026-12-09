<p align="center">
  <img src="docs/assets/TriageFlow_Banner.png" alt="TriageFlow: multi-company help desk with per-company data isolation" width="900">
</p>

<p align="center">
  <a href="https://github.com/Zachgille/triageflow/actions/workflows/ci.yml"><img src="https://github.com/Zachgille/triageflow/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
</p>

TriageFlow is a help desk for support teams. Many companies can share one copy of the app, and each company only ever sees its own tickets, comments, and reports. In the code, each company is called a **tenant** and has its own **workspace**. Support agents work through a queue of tickets, reply to customers, and leave internal notes for their team, while background jobs flag tickets that miss their response deadlines.

I built TriageFlow to show backend-heavy full-stack engineering: keeping each company's data separate, enforcing access rules on the server, audit logging, background jobs, and measured performance.

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Architecture](#architecture)
- [Running the Tests](#running-the-tests)
- [Benchmarks](#benchmarks)
- [Security Model](#security-model)
- [FAQ](#faq)
- [Documentation](#documentation)
- [License](#license)

## Features

- **Company separation (multi-tenancy).** Every company-owned table has a `tenant_id` column, and every query is limited to one company.
- **Sign-in through Clerk**, with TriageFlow keeping its own users, memberships, roles, and permissions.
- **Role-based access control (RBAC)** checked on the server for every protected request, using a per-request `RequestContext` that records who is asking and for which company.
- **Ticket handling:** a ticket queue, ticket details, new tickets, status changes, assignment, public replies, and internal notes.
- **Audit log** entries written in the same database transaction as the ticket or comment change they record.
- **Service-level agreement (SLA) deadlines** for first response and resolution, with background jobs that record missed deadlines and are safe to run more than once.
- **Analytics:** daily summary jobs, protected analytics endpoints, and a dashboard that only shows what your role allows.
- **Cursor-based paging** for long ticket and comment lists.
- **Performance testing:** a large, repeatable benchmark dataset and k6 load tests.
- **Integration tests** against a real PostgreSQL database for company separation, permissions, paging, auditing, and transactions.

## Quick Start

### Prerequisites

- [Git](https://git-scm.com/downloads)
- [Node.js](https://nodejs.org/) 22 or 24 (LTS). These include Corepack, which installs the right version of `pnpm` for you.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), which runs PostgreSQL and Redis locally
- A free [Clerk](https://clerk.com/) account, for the sign-in keys

### Get the code

```bash
git clone https://github.com/Zachgille/triageflow.git
cd triageflow
```

### Install and set up the database

TriageFlow was developed and tested on Windows. On macOS and Linux, the commands are the same except for copying the `.env` file.

**Windows (PowerShell):**

```powershell
corepack pnpm install
Copy-Item .env.example .env
corepack pnpm infra:up
corepack pnpm db:migrate
corepack pnpm db:generate
corepack pnpm db:seed
```

**macOS or Linux (Terminal):**

```bash
corepack pnpm install
cp .env.example .env
corepack pnpm infra:up
corepack pnpm db:migrate
corepack pnpm db:generate
corepack pnpm db:seed
```

If you already have a configured `.env`, keep it instead of overwriting it.

### Add your Clerk keys

Create an application in the Clerk dashboard, copy its development keys, and add them to `.env`:

```text
CLERK_SECRET_KEY="sk_test_..."
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY="pk_test_..."
CLERK_AUTHORIZED_PARTIES="http://localhost:3000"
```

Then check the file. This reports missing values without printing your secrets:

```bash
corepack pnpm env:doctor
```

### Run the application

Start the web app, API, and worker together:

```bash
corepack pnpm dev
```

Or run each one in its own terminal:

```bash
corepack pnpm --filter @triageflow/api dev
corepack pnpm --filter @triageflow/web dev
corepack pnpm --filter @triageflow/worker dev
```

Open `http://localhost:3000/onboarding` to sign in, set up your profile, create a workspace, and go to the ticket queue.

## Usage

### A typical support workflow

1. **Sign in and set up your workspace.** The first time, the onboarding page creates your profile and your first workspace.
2. **Open the ticket queue.** It lists only your company's tickets, with each ticket's status, priority, assignee, requester, and creation time.
3. **Filter the queue and pick a ticket** that needs attention.
4. **Read the ticket.** The detail page shows its description and the full conversation.
5. **Update it.** Change its status or assign it to someone, if your role allows it.
6. **Reply or leave a note.** Post a public reply to the customer, or an internal note that only your team can see.

The two clips below show steps 2–3 and steps 5–6.

### Review and triage support tickets

The ticket queue shows your company's support requests. Filter it, then open a ticket to work on it.

<p align="center">
  <img src="docs/assets/triageticket.gif" alt="Filtering the ticket queue and opening a ticket in TriageFlow" width="900">
</p>

### Update a ticket and choose who sees a comment

On a ticket's page, agents with the right permissions can change its status, assign it, and add comments. Each comment is either a public reply the customer sees or an internal note for the support team.

<p align="center">
  <img src="docs/assets/internalnote.gif" alt="Updating a ticket and adding a public reply or an internal note in TriageFlow" width="900">
</p>

## Architecture

TriageFlow is a modular monolith, meaning one API application organized into modules, plus a separate worker process for background jobs.

<p align="center">
  <img src="docs/assets/TriageFlow_System_Overview.png" alt="TriageFlow system overview: the support agent uses the Next.js web app, which sends requests with a Clerk sign-in token to the NestJS API, which reads and writes one company's data in PostgreSQL. A separate worker schedules jobs in Redis and BullMQ and records SLA breaches and daily stats in PostgreSQL." width="1000">
</p>

The main components are:

- `apps/web`: Next.js frontend (React, Tailwind CSS)
- `apps/api`: NestJS + Fastify API
- `apps/worker`: BullMQ worker process
- `packages/db`: Prisma schema and database client
- `packages/config`: shared checks for runtime settings
- `packages/shared`: shared TypeScript types
- `infra`: Docker Compose (PostgreSQL 16, Redis 7) and k6 load-test scripts

The API makes every access decision. Clerk only confirms who someone is. TriageFlow's own database records which companies each person belongs to and what their role lets them do. Before the API reads or changes anything, it works out who is asking and for which company, and every database lookup is limited to that company. The code that handles web requests never talks to the database directly. It goes through a data layer that applies that limit every time.

The worker runs scheduled jobs through Redis and BullMQ. It checks for tickets that missed their SLA deadlines and builds the daily analytics summaries. It follows the same one-company-at-a-time rule as the API, and the database rejects duplicate records, so a job that runs twice doesn't create duplicates.

### How a new comment is checked and saved

Every comment passes the same checks before anything is written. A request without a valid sign-in token, from someone who is not an active member of the company, without permission for that kind of comment, or for another company's ticket is stopped with nothing saved.

<p align="center">
  <img src="docs/assets/TriageFlow_Comment_Workflow.png" alt="TriageFlow comment workflow: the browser sends the comment; the API checks the sign-in token and company membership; CommentService checks the comment permission and that the ticket belongs to the company; PostgreSQL saves the comment and an audit log entry in one transaction. Failed checks stop the request with a 401, 403, or 404. A public staff reply marks the ticket as answered; an internal note never counts as a reply." width="1000">
</p>

Both diagrams are generated from code in [`docs/assets/make_diagrams.py`](docs/assets/make_diagrams.py) (Python and Matplotlib).

## Running the Tests

Run these from the repository root:

| Command | What it does |
| --- | --- |
| `corepack pnpm lint` | Checks code style and common mistakes (ESLint) |
| `corepack pnpm typecheck` | Checks TypeScript types in every app and package |
| `corepack pnpm build` | Builds every app and package |
| `corepack pnpm test` | Runs the unit and component tests (Vitest, React Testing Library) |
| `corepack pnpm test:integration` | Runs API tests against a real PostgreSQL database (see below) |
| `corepack pnpm db:validate` | Checks that the Prisma database schema is valid |
| `corepack pnpm db:generate` | Regenerates the Prisma database client after a schema change |

The integration tests use their own database, `triageflow_test`, so they never touch your development data. Start Docker first with `corepack pnpm infra:up`. The test runner creates the database if it doesn't exist, sets up its tables, and adds only the test data it needs. The tests sign in with a built-in test user, so they don't need Clerk keys. To use a different test database, set `TEST_DATABASE_URL` in `.env`.

## Benchmarks

You don't need any of this to run TriageFlow. The benchmarks use a separate, much larger dataset for measuring performance under load:

- 10 tenants
- 500 users
- 50,000 tickets
- 250,000 comments
- 500,000 audit logs
- SLA breaches and analytics rollups

A full local run with [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/), a load-testing tool, simulated 20 users for 5 minutes. The measured read endpoints met the target of answering 95% of requests in under 150 ms (the p95 time).

Adding a database index, chosen by reading PostgreSQL's query plan, let the ticket queue read tickets in order directly instead of scanning and sorting the whole table. That cut the queue's p95 time from **42.00 ms to 17.59 ms** under the documented local test conditions.

To run the benchmarks, install k6, then:

```bash
corepack pnpm db:seed:large
corepack pnpm db:bench:counts
corepack pnpm bench:k6:tickets
corepack pnpm bench:k6:comments
corepack pnpm bench:k6:mixed
```

The benchmarks sign in with a development-only shortcut that works only when `NODE_ENV=development` and `CLERK_DEV_BEARER_AUTH=true`. Never turn it on in production.

## Security Model

Hiding buttons in the web app is only a convenience. The API checks sign-in, which company the request is for, membership in that company, and permissions on every protected route, so a request can't get around them.

A user can't open another company's tickets or comments, because every data lookup is limited to the requesting company, both in the code and in the database's relationships. Internal notes are only returned to users with internal-note permission.

## FAQ

### `corepack pnpm infra:up` says `docker-compose` isn't recognized

Install Docker Desktop, then restart your terminal. The setup scripts call `docker-compose`, which Docker Desktop provides.

### PostgreSQL won't start because port 5432 is already in use

Another copy of PostgreSQL is probably running. Stop it, or change the host port in `infra/docker-compose.yml` and update the port in `DATABASE_URL` in `.env` to match.

### `corepack pnpm db:migrate` can't connect to the database

Check that the containers are running with `docker-compose -f infra/docker-compose.yml ps`, check that `DATABASE_URL` in `.env` has the right host and port, and look for errors with `corepack pnpm infra:logs`. Then run the migration again.

### Sign-in doesn't work

Run `corepack pnpm env:doctor`. It warns when the Clerk keys are missing or still placeholders. Also check that `CLERK_AUTHORIZED_PARTIES` matches the address you open the app at (`http://localhost:3000`).

### My new workspace has no tickets

That's expected. A new workspace starts empty. Create a ticket from the queue to get started.

## Documentation

- [docs/README.md](docs/README.md): documentation index
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): architecture in depth
- [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md): 3-5 minute walkthrough script
- [docs/PERFORMANCE.md](docs/PERFORMANCE.md): benchmark methodology and results
- [docs/TEST_PLAN.md](docs/TEST_PLAN.md): test strategy
- [docs/SECURITY.md](docs/SECURITY.md): threat model
- [docs/LOCAL_DEV.md](docs/LOCAL_DEV.md): local setup

## License

TriageFlow is released under the [MIT License](LICENSE).

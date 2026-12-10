# AGENTS.md — Lead-Capture Platform

## 1. Purpose and Engineering Principles

This document defines the engineering standards and working guidelines for AI coding agents and automated assistants operating in this repository.

All agents must follow these principles when modifying application code, configuration, documentation, tests, or infrastructure:

- Understand the existing architecture before making changes.
- Prefer simple, maintainable, and well-tested solutions.
- Follow established project conventions and avoid unnecessary refactoring.
- Prioritize security, reliability, and data integrity.
- Preserve existing functionality unless a change explicitly requires otherwise.
- Validate changes using the tools and infrastructure available in the current environment.
- Report completed work, test results, and limitations accurately.

These instructions take precedence over general coding preferences or assumptions.

## 2. Environment and Infrastructure Policy

### 2.1 Preserve the Existing Development Environment

Do not install, enable, or modify system-level applications on the user's physical/local machine.

This restriction includes Docker, PostgreSQL, Redis, Node.js, system runtimes, database servers, and other system-level development or infrastructure applications.

Do not bypass this restriction through alternative package managers, installation scripts, binary downloads, privileged commands, or automated setup processes.

Python dependencies may be installed inside an existing project virtual environment when this follows the established project workflow and does not modify the host system.

### 2.2 Environment-Aware Execution

Development environments differ between machines. Do not assume that a particular operating system, runtime, database server, container engine, or infrastructure service is available.

Before executing environment-dependent tasks:

1. Inspect the current repository configuration.
2. Check whether the required tools and services are available.
3. Identify the configured development and database environments.
4. Use the existing environment when the required capabilities are available and authorized.
5. Do not change system configuration or install missing applications to make a task executable.

Prefer the environment already configured for the project rather than introducing alternative infrastructure.

### 2.3 Remote and External Infrastructure

Some development environments may rely on remote Linux servers, virtual machines, containers, or externally hosted services.

When the project is configured to use such infrastructure:

- Use the designated environment when authorized access is available.
- Respect its existing configuration and connection strategy.
- Do not assume remote infrastructure is accessible from every development session.
- Do not claim to have executed commands remotely unless the execution was actually observed.
- Never transfer secrets, private keys, credentials, or production data through unapproved mechanisms.

If a required application or service is unavailable locally, check whether an existing authorized remote environment is configured for that purpose.

If neither environment is available, stop the affected operation, report the blocker, and provide the commands needed to execute it in an appropriately configured environment.

### 2.4 Environment Verification

Check relevant tools before relying on them.

Examples:

```bash
command -v python
python --version

command -v pytest
pytest --version

command -v docker
docker --version

command -v psql
psql --version
```

Only check tools relevant to the current task. Do not assume that dependencies listed in project configuration are installed or that infrastructure services are running.

## 3. Repository-First Development Workflow

Follow this workflow before implementing non-trivial changes.

### 3.1 Understand the Existing Project

Inspect:

1. Repository structure and current Git status.
2. `README.md` and `AGENTS.md`.
3. Project plans and relevant technical documentation.
4. Existing application architecture and implementation.
5. Configuration, dependencies, database models, and migrations.
6. Existing tests and established coding conventions.

Documentation describes intended behavior, not necessarily implemented functionality. Verify the actual implementation before relying on architectural assumptions.

### 3.2 Plan Changes

For non-trivial tasks:

- Identify the problem and expected behavior.
- Determine which existing components are affected.
- Outline the implementation approach.
- Identify relevant files and tests.
- Identify any infrastructure or external dependencies required.

Avoid unnecessary complexity, speculative features, and unrelated changes.

### 3.3 Implementation Standards

- Make the smallest coherent change that satisfies the requirement.
- Reuse existing services, utilities, schemas, and dependencies where appropriate.
- Follow existing naming, formatting, and architectural conventions.
- Maintain clear separation of responsibilities.
- Avoid duplicating business logic.
- Preserve backward compatibility where practical.
- Add or update tests when behavior changes.
- Keep documentation aligned with material implementation changes.

### 3.4 Git and Existing Changes

- Inspect Git status before modifying files.
- Preserve existing uncommitted changes.
- Do not overwrite user work.
- Do not reset, clean, force-push, or perform destructive Git operations without explicit authorization.
- Keep commits focused and descriptive when asked to commit changes.

## 4. Project Context and Architecture

This repository contains a SaaS-style lead-capture platform with embeddable widgets.

The intended technology stack includes:

- Python and FastAPI.
- PostgreSQL.
- SQLAlchemy and Alembic.
- Docker Compose.
- pytest and HTTPX.
- Browser-side JavaScript for widget embedding.

Treat these as architectural goals and verify the current implementation before making assumptions about available functionality.

### 4.1 Core System Capabilities

The platform is expected to support:

- Authentication and workspace management.
- Multi-tenant data isolation.
- Widget creation and configuration.
- Public widget configuration endpoints.
- Cross-origin form submissions.
- Input validation and safe error responses.
- Persistent submission storage.
- Dashboard queries and analytics.
- Geolocation provider fallback.
- Optional email and webhook delivery.
- Retry handling and failure tracking.
- Database migrations, indexing, and idempotency.

Maintain consistency with the existing architecture when implementing these capabilities.

Do not introduce architectural changes without understanding their impact on existing components.

## 5. Security and Reliability Standards

Security and reliability must be considered part of every relevant implementation, especially for public endpoints and multi-tenant functionality.

### 5.1 Authentication and Tenant Isolation

- Enforce workspace ownership in server-side queries and service logic.
- Never rely exclusively on client-supplied workspace, widget, or resource identifiers.
- Prevent users from accessing resources belonging to other tenants.
- Apply authorization checks consistently across relevant endpoints.

### 5.2 Input Validation and Public Endpoints

- Validate all untrusted input.
- Apply appropriate request body size limits.
- Bound pagination and query parameters.
- Return safe and consistent error responses.
- Apply appropriate rate limiting and spam prevention.
- Validate CORS policies for public widget interactions.
- Avoid exposing internal implementation details through API errors.

### 5.3 External Integrations

- Apply appropriate timeouts to external service requests.
- Prevent SSRF in webhook and URL-fetching functionality.
- Validate webhook destinations and block unsafe internal network targets.
- Handle provider failures without unnecessarily interrupting core submission processing.
- Use bounded retries and appropriate failure states.

### 5.4 Data Integrity and Observability

- Use database transactions where appropriate.
- Maintain idempotency for operations that may be retried.
- Avoid duplicate processing of submissions and webhook events.
- Keep sensitive information out of application logs.
- Never commit real credentials, tokens, private keys, or production data.
- Use environment-based configuration for secrets and deployment-specific settings.

## 6. Dependencies, Configuration, and Testing

### 6.1 Dependency Management

- Prefer existing dependencies over introducing new ones.
- Check whether the existing stack already provides the required functionality before adding dependencies.
- Explain the need for new dependencies when proposing architectural changes.
- Identify any additional system-level prerequisites introduced by a proposed change.
- Do not install missing system applications.
- Keep environment-specific configuration outside source code.
- Maintain `.env.example` with placeholders rather than real credentials.
- Preserve the project's configured database hosts, connection strategies, and service dependencies.
- Do not modify infrastructure configuration merely to accommodate limitations in the current environment.

### 6.2 Testing Standards

Tests should validate expected functionality and relevant failure scenarios.

Prioritize:

- Unit tests for business logic.
- API tests for request validation and response behavior.
- Integration tests for database operations.
- Security tests for authentication and tenant isolation.
- Failure-handling tests for external integrations.
- End-to-end tests for important user workflows.

Use the existing testing framework and project conventions.

### 6.3 Environment-Aware Testing

Run tests using the infrastructure and tools available in the configured development environment.

Depending on the environment, this may include:

- Local development tools and services.
- Docker and Docker Compose.
- Local or remote PostgreSQL instances.
- Remote Linux servers or virtual machines.
- Other configured external services.

Do not assume that infrastructure must run locally or that a remote environment is always required.

If a required prerequisite is unavailable:

1. Do not attempt to install it.
2. Identify which tests or operations are affected.
3. Continue with independent tests where possible.
4. Report blocked checks and their reasons.
5. Provide the exact commands needed to run the blocked checks in an appropriately configured environment.

Classify test results accurately:

- **PASSED:** Executed successfully.
- **FAILED:** Executed but encountered a failure.
- **BLOCKED:** Could not execute because a prerequisite or environment was unavailable.
- **NOT RUN:** Not executed because it was unnecessary or outside the task scope.

Never report a blocked or unexecuted test as passed.

## 7. Documentation and Completion Reporting

### 7.1 Documentation

Update relevant documentation when changes materially affect:

- API contracts.
- Database schemas or migrations.
- Authentication or authorization.
- Security requirements.
- Application architecture.
- Configuration and environment variables.
- External integrations.
- Deployment or operational procedures.

Keep documentation accurate and consistent with the actual implementation.

Avoid unnecessary documentation changes for minor internal modifications.

### 7.2 Completion Report

After completing a task, provide a concise summary appropriate to its scope.

For non-trivial changes, include:

**Changed**
- Files modified or added.
- Main functionality or behavior implemented.

**Tested**
- Exact commands executed.
- Results of each relevant check.

**Blocked / Not Run**
- Tests or operations that could not be completed.
- Reasons for any limitations.
- Required VM commands or follow-up actions.

**Environment**
- Confirm that no missing system applications were installed.
- Mention any environment changes relevant to the task.

**Follow-up**
- Remaining issues, prerequisites, or decisions requiring attention.

Keep reports proportional to the complexity of the task. Do not claim that a test passed, a migration ran, a service started, or an infrastructure operation completed unless its execution was actually observed.

---

**General principle:** Make changes that are secure, maintainable, consistent with the existing architecture, and verifiable within the available development environment. Prioritize correctness over unnecessary complexity.

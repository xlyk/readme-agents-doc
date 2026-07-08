# Stack fingerprints

Signals that identify a stack in one look. Ordered by "cheap to detect".

## Python

| Signal | Implication |
|---|---|
| `pyproject.toml` | Modern packaging |
| `requirements.txt` + no `pyproject.toml` | Legacy, pip-installed |
| `poetry.lock` | Poetry |
| `uv.lock` | uv |
| `Pipfile` | Pipenv |
| `setup.py` only | Legacy setuptools |
| `tox.ini` | Multi-env tests |
| `[tool.pytest.ini_options]` in pyproject | pytest |
| `[tool.ruff]` | ruff format+lint |
| `mypy.ini` / `[tool.mypy]` | static types enforced |
| `manage.py` | Django |
| `wsgi.py` / `asgi.py` | web server entry |
| `alembic.ini` | Alembic migrations |
| `celery.py` / `celeryconfig.py` | Celery workers |

## JavaScript / TypeScript

| Signal | Implication |
|---|---|
| `package.json` | required root |
| `tsconfig.json` | TypeScript |
| `pnpm-lock.yaml` / `yarn.lock` / `bun.lockb` | pkg manager preference |
| `next.config.*` | Next.js |
| `nuxt.config.*` | Nuxt |
| `remix.config.*` | Remix |
| `astro.config.*` | Astro |
| `vite.config.*` | Vite |
| `webpack.config.js` | Webpack |
| `.eslintrc*` / `eslint.config.js` | ESLint |
| `.prettierrc*` | Prettier |
| `jest.config.*` / `vitest.config.*` | jest / vitest |
| `playwright.config.*` | Playwright |
| `turbo.json` / `nx.json` | monorepo tooling |

## Rust

| Signal | Implication |
|---|---|
| `Cargo.toml` | required |
| `[[bin]]` sections | CLI targets |
| `[lib]` section | library crate |
| `[[workspace]]` / `[workspace]` | workspace / monorepo |
| `edition = "2021"` | modern Rust |
| `rustfmt.toml` | custom formatter |
| `clippy.toml` | custom lints |
| `.cargo/config.toml` | custom build config |
| `deny.toml` | cargo-deny |
| `just` in `Justfile` | task runner |

## Go

| Signal | Implication |
|---|---|
| `go.mod` | required |
| `cmd/*/main.go` | multi-binary layout |
| `internal/` | internal packages |
| `pkg/` | public packages |
| `Makefile` targets `build`/`test` | conventional |
| `.golangci.yml` | golangci-lint |
| `Dockerfile` in root | containerized deploy |

## Ruby

| Signal | Implication |
|---|---|
| `Gemfile` / `Gemfile.lock` | required |
| `config/application.rb` | Rails |
| `config.ru` | Rack |
| `spec/` | RSpec |
| `test/` | Minitest |
| `.rubocop.yml` | RuboCop |

## Java / Kotlin / JVM

| Signal | Implication |
|---|---|
| `pom.xml` | Maven |
| `build.gradle` / `build.gradle.kts` | Gradle |
| `gradle/wrapper/` | Gradle Wrapper |
| `settings.gradle*` w/ include(...) | multi-module |
| `application.properties` / `application.yml` | Spring Boot |

## Databases / infra

| Signal | Implication |
|---|---|
| `alembic/`, `migrations/`, `db/migrate/` | ORM migrations |
| `docker-compose.yml` with `postgres:` | Postgres locally |
| `docker-compose.yml` with `redis:` | Redis cache |
| `docker-compose.yml` with `nats:`/`rabbitmq:` | pub/sub |
| `Dockerfile` w/ multistage build | production image |
| `.dockerignore` | curated build ctx |
| `helm/`, `kustomization.yaml` | Kubernetes |
| `terraform/`, `*.tf` | Terraform IaC |
| `pulumi.yaml` | Pulumi IaC |
| `serverless.yml` | Serverless Framework |
| `wrangler.toml` | Cloudflare Workers |
| `netlify.toml` | Netlify |
| `vercel.json` | Vercel |

## CI

| Signal | Implication |
|---|---|
| `.github/workflows/*.yml` | GitHub Actions |
| `.gitlab-ci.yml` | GitLab CI |
| `.circleci/config.yml` | CircleCI |
| `Jenkinsfile` | Jenkins |
| `azure-pipelines.yml` | Azure Pipelines |
| `.buildkite/pipeline.yml` | Buildkite |
| `bitbucket-pipelines.yml` | Bitbucket |

## Documentation

| Signal | Implication |
|---|---|
| `docs/` w/ `.rst` files | Sphinx |
| `mkdocs.yml` | MkDocs |
| `docusaurus.config.*` | Docusaurus |
| `docs/`  w/ `.md` files only | plain Markdown |
| `book.toml` | mdBook |
| `_config.yml` | Jekyll |

## Testing frameworks

| Signal | Implication |
|---|---|
| `pytest.ini` / `conftest.py` | pytest (Python) |
| `phpunit.xml` | PHPUnit |
| `karma.conf.js` | Karma (JS) |
| `cypress.config.*` | Cypress |
| `.playwright/` | Playwright |
| `k6/` | k6 load tests |
| `benches/` | Rust benchmarks |

Use these fingerprints to pick the right template variables. When two signals conflict, prefer the newer/lock-file-backed one.

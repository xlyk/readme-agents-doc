# ast-grep patterns

Load only when `SG_MODE=on`. All patterns use ast-grep's structural syntax; `$VAR` matches a single node, `$$$` matches zero or more.

## Invocation

```sh
sg -p '<pattern>' -l <language> [--json | --context 2]
```

Wrap through `scripts/sg_query.sh` — it handles the "not installed" fallback and RTK compression.

## Deprecations

```sh
# Python
sg -p '@deprecated' -l python
sg -p 'warnings.warn($$$)' -l python

# JavaScript / TypeScript
sg -p '/** @deprecated $$$ */' -l js
sg -p '/** @deprecated $$$ */' -l ts

# Rust
sg -p '#[deprecated]' -l rust
sg -p '#[deprecated(note = $NOTE)]' -l rust

# Go
sg -p '// Deprecated: $$$' -l go
```

## Public API surface

Get a list of exported entities without reading whole files.

```sh
# Python: top-level defs starting without underscore
sg -p 'def $NAME($$$): $$$' -l python

# TypeScript: exports
sg -p 'export function $NAME($$$) { $$$ }' -l ts
sg -p 'export class $NAME { $$$ }' -l ts
sg -p 'export const $NAME = $$$' -l ts

# Rust: public fns / structs / traits
sg -p 'pub fn $NAME($$$) $$$' -l rust
sg -p 'pub struct $NAME $$$' -l rust
sg -p 'pub trait $NAME $$$' -l rust

# Go: exported (capitalized) fns
sg -p 'func $NAME($$$) $$$' -l go   # then filter starts-uppercase in agent
```

## "Reads like a bug" surfaces

Fast gotcha candidates:

```sh
# Rust
sg -p 'unwrap()' -l rust
sg -p 'expect($MSG)' -l rust
sg -p 'panic!($$$)' -l rust
sg -p 'todo!()' -l rust
sg -p 'unimplemented!()' -l rust

# Python
sg -p 'raise NotImplementedError' -l python
sg -p 'assert False' -l python

# JS / TS
sg -p 'throw new Error($MSG)' -l js
sg -p 'console.warn($$$)' -l js
```

## Env-var guards

Env var reads often indicate optional behavior or gotchas.

```sh
# Python
sg -p 'os.environ.get($NAME)' -l python
sg -p 'os.environ[$NAME]' -l python
sg -p 'os.getenv($NAME)' -l python

# JS / TS
sg -p 'process.env.$NAME' -l ts

# Go
sg -p 'os.Getenv($NAME)' -l go

# Rust
sg -p 'std::env::var($NAME)' -l rust
```

## Feature-flag / cfg checks

```sh
# Rust
sg -p '#[cfg(feature = $F)]' -l rust
sg -p 'cfg!(feature = $F)' -l rust
sg -p '#[cfg(target_os = $OS)]' -l rust

# Python
sg -p 'if $FLAG:' -l python   # too noisy — filter to constants

# TS
sg -p 'if (process.env.$X) { $$$ }' -l ts
```

## HTTP entrypoints

```sh
# FastAPI
sg -p '@app.get($PATH)' -l python
sg -p '@app.post($PATH)' -l python
sg -p '@router.get($PATH)' -l python

# Express
sg -p 'app.get($PATH, $$$)' -l ts
sg -p 'app.post($PATH, $$$)' -l ts
sg -p 'router.$METHOD($PATH, $$$)' -l ts

# Axum (Rust)
sg -p 'Router::new().route($PATH, $$$)' -l rust

# Gin (Go)
sg -p 'router.GET($PATH, $HANDLER)' -l go
sg -p 'router.POST($PATH, $HANDLER)' -l go
```

## Auth / secret handling

Highest-value patterns for the Security section of AGENTS.md.

```sh
# Common secret readers
sg -p 'os.environ["$X_TOKEN"]' -l python
sg -p 'os.environ["$X_KEY"]' -l python
sg -p 'process.env.$X_TOKEN' -l ts
sg -p 'process.env.$X_KEY' -l ts

# JWT / crypto usage
sg -p 'jwt.encode($$$)' -l python
sg -p 'jsonwebtoken.sign($$$)' -l ts
```

## Idempotence for re-runs

ast-grep queries are read-only; safe to re-run. Cache results in `.readme-agents-doc/ast-cache/` (planned) when scanning large repos.

## Fallbacks when SG_MODE=off

Every pattern above has a coarse ripgrep equivalent. The skill runs the ripgrep fallback automatically when ast-grep isn't installed; findings are lower-precision but the pipeline never blocks on `SG_MODE=off`.

## Debugging patterns

- Test a pattern with `sg -p 'pattern' -l lang --context 3` first
- Use `--json` for programmatic consumption
- If a pattern returns nothing, try widening ($NAME → $$$) or removing outer syntax
- Fresh ast-grep releases add languages; check `sg --version` when a language fails to parse

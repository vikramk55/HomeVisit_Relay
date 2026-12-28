# Deployment and operations

## Local native or Docker

Native setup: README. SQLite only for local mode; one service day and one backend process. Use native Ollama on the same host if desired. Docker local intentionally uses mock, not host networking.

~~~powershell
docker compose up --build -d
docker compose ps
docker compose logs --tail 50 backend
~~~

Visit http://127.0.0.1:5173. API loopback 8000. Stop with docker compose down; down -v deletes the synthetic volume. Containers use non-root users, read-only root filesystems, dropped capabilities and no-new-privileges. Docker binaries were unavailable for actual image/compose testing.

## Protected synthetic staging

This path requires independently provisioned infrastructure and identity. It is not an approved real healthcare deployment.

### Configure identity

Register an OIDC public SPA with Authorization Code + PKCE, redirect https://<relay-domain>/auth/callback and post-logout https://<relay-domain>/, API audience and delegated access scope. Configure MFA with the IdP. Access token must expose azp or client_id, and scope or scp. Supply:
- FRONTEND_ORIGIN: exact HTTPS origin
- OIDC_ISSUER: token issuer / OIDC authority
- OIDC_AUDIENCE: API audience
- OIDC_CLIENT_ID: public SPA ID (not secret)
- OIDC_SCOPE: exact token scope word
- OIDC_REQUEST_SCOPE: requested full API scope URI if different
- OIDC_JWKS_FILE: approved public RSA JWKS path, never private keys
- IDENTITY_FILE: restricted assignment file; unique subject and principal IDs; use identities.example.json as structure.

Rotate JWKS and identity assignments atomically; read on every request. Unknown tokens and unmapped subjects fail closed. Demo login/reset denied in protected mode. No live IdP integration exercised.

### PostgreSQL

Use private managed PostgreSQL with TLS, at-rest encryption, KMS and backups. Terraform in infra/terraform provisions the private DB foundation only; supply existing VPC/subnets/application SG/key, review plan. Use encrypted locked state, no credential variables/state. Terraform and cloud access were unavailable for plan/apply. App tier networking, private ingress, secret access and monitoring remain deployment-owner tasks.

Create a restricted migration account to initialize schema; inject DSN from a restricted secret file (DATABASE_URL_FILE) with sslmode=verify-full and correct sslrootcert. Never commit the value. Runtime account should have only CONNECT, USAGE on application schema and SELECT/INSERT/UPDATE/DELETE on the five explicit tables, not CREATE/DROP or ownership. PostgreSQL concurrency adapter was verified against a disposable local instance; the managed TLS path was not exercised.

With approved settings and migration credential injected, from root:

~~~powershell
$env:APP_ENV = "production"
$env:PYTHONPATH = "backend"
# Set FRONTEND_ORIGIN, OIDC_* / IDENTITY_FILE and DATABASE_URL_FILE.
.\.venv\Scripts\python.exe -m app.admin_cli init-schema
# Explicit fictional sample only, for protected staging:
.\.venv\Scripts\python.exe -m app.admin_cli seed-demo --confirm-synthetic
~~~

Replace migration DSN with least-privilege runtime credential. No real clinical record creation/source integration implemented.

### Reverse proxy and protected Compose

Review docker/nginx.production.example.conf; copy outside repo and substitute the exact approved identity origin(s) for discovery/token calls, retain CSP and limit policy. Set NGINX_CONFIG_FILE to its path. Set DATABASE_URL_SECRET_FILE (managed secret file), DATABASE_CA_FILE, OIDC_JWKS_FILE, IDENTITY_FILE to authorized paths readable by container UID 10001. DSN must reference mounted CA /run/config/db-ca.pem. Do not commit private config/secrets.

Deploy an approved TLS-terminating proxy/load balancer with access only to loopback frontend port 8080. Enforce HTTPS/HSTS, restricted ingress, exact origins and egress; no backend DB or Ollama public port. Protected profile uses mock. Local inference in protected mode needs approved loopback Ollama service isolation, resource caps and license review.

~~~powershell
docker compose -f docker-compose.production.yml up --build -d
docker compose -f docker-compose.production.yml ps
~~~

Not executed here. Production gates: independent security/code review, actual IdP tenant and access lifecycle, TLS ingress configuration, infrastructure validation, image scan/SBOM/signing, performance/load checks, backup/restore, monitoring/alert drills, customer and domain acceptance. Do not use real patient data.

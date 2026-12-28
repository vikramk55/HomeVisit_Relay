"""Synthetic RSA/OIDC tests, configuration hardening and authorization."""

import json
from time import time

import jwt
import pytest
from app.config import Settings
from app.oidc_auth import OidcAuthenticator
from app.schemas import Principal
from app.seed import PERSONAS
from cryptography.hazmat.primitives.asymmetric import rsa


@pytest.fixture
def oidc(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update({"kid": "synthetic-key", "alg": "RS256", "use": "sig"})
    jwks_file = tmp_path / "jwks.json"
    jwks_file.write_text(json.dumps({"keys": [jwk]}))
    identities = tmp_path / "identities.json"
    identities.write_text(
        json.dumps([{"subject": "test-subject", "principal": PERSONAS["coordinator"].model_dump()}])
    )
    settings = Settings(
        app_env="production",
        frontend_origin="https://relay.example.test",
        oidc_issuer="https://identity.example.test",
        oidc_audience="relay-api",
        oidc_client_id="relay-spa",
        oidc_scope="relay.access",
        oidc_jwks_file=str(jwks_file),
        identity_file=str(identities),
        database_url="postgresql://db.example.test/relay?sslmode=verify-full",
    )
    return settings, key


def token(settings, key, **overrides):
    claims = {
        "iss": settings.oidc_issuer,
        "aud": settings.oidc_audience,
        "sub": "test-subject",
        "iat": int(time()),
        "exp": int(time()) + 300,
        "azp": settings.oidc_client_id,
        "scope": settings.oidc_scope,
    }
    return jwt.encode(
        {**claims, **overrides}, key, algorithm="RS256", headers={"kid": "synthetic-key"}
    )


def test_verified_oidc_identity(oidc):
    settings, key = oidc
    settings.validate()
    principal = OidcAuthenticator(settings).resolve(token(settings, key))
    assert isinstance(principal, Principal)
    assert principal.role == "coordinator"


@pytest.mark.parametrize(
    "override",
    [
        {"aud": "wrong"},
        {"iss": "https://other.example.test"},
        {"sub": "unmapped"},
        {"scope": "unrelated"},
        {"azp": "other-app"},
        {"exp": 1},
    ],
)
def test_invalid_oidc_claims_denied(oidc, override):
    settings, key = oidc
    assert OidcAuthenticator(settings).resolve(token(settings, key, **override)) is None


def test_wrong_signing_key_denied(oidc):
    settings, _ = oidc
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert OidcAuthenticator(settings).resolve(token(settings, key)) is None


def test_production_no_insecure_defaults():
    with pytest.raises(ValueError):
        Settings(app_env="production").validate()
    with pytest.raises(ValueError):
        Settings(frontend_origin="http://0.0.0.0:5173").validate()


def test_production_non_tls_database_rejected(oidc):
    from dataclasses import replace

    settings, _ = oidc
    with pytest.raises(ValueError):
        replace(
            settings, database_url="postgresql://db.example.test/relay?sslmode=disable"
        ).validate()

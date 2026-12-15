import copy

import pytest
from utils import get_schema_object_validator


SECRET = {"path": "path/to/creds", "field": "role_id"}

APPROLE_AUTH = {
    "provider": "approle",
    "kubeRoleName": "vault-manager",
    "secretEngine": "kv_v2",
    "roleID": SECRET,
    "secretID": {**SECRET, "field": "secret_id"},
}

TOKEN_AUTH = {
    "provider": "token",
    "secretEngine": "kv_v2",
    "token": {**SECRET, "field": "token"},
}

KUBERNETES_AUTH = {
    "provider": "kubernetes",
    "kubeRoleName": "vault-manager",
    "secretEngine": "kv_v2",
}


def instance(auth):
    return {
        "$schema": "/vault-config/instance-1.yml",
        "labels": {"service": "vault-ent.stage.example.com"},
        "name": "vault-ent-stage",
        "description": "Vault Enterprise staging instance",
        "address": "https://vault-ent.stage.example.com",
        "namespace": "admin",
        "auth": copy.deepcopy(auth),
    }


@pytest.fixture
def validator(schemas):
    return get_schema_object_validator(schemas, "/vault-config/instance-1.yml")


@pytest.mark.parametrize("auth", [APPROLE_AUTH, TOKEN_AUTH])
def test_existing_providers_still_valid(validator, auth):
    assert validator.is_valid(instance(auth))


def test_kubernetes_provider_valid(validator):
    assert validator.is_valid(instance(KUBERNETES_AUTH))


@pytest.mark.parametrize(
    "mount",
    ["kubernetes", "kubernetes-mycluster", "k8s/cluster.a_1"],
)
def test_kubernetes_provider_with_mount_valid(validator, mount):
    assert validator.is_valid(instance({**KUBERNETES_AUTH, "kubeAuthMount": mount}))


@pytest.mark.parametrize(
    "mount",
    ["", "/kubernetes", "kubernetes/", "kube//rnetes", "kube rnetes", 123],
)
def test_kubernetes_provider_invalid_mount(validator, mount):
    assert not validator.is_valid(
        instance({**KUBERNETES_AUTH, "kubeAuthMount": mount})
    )


def test_kubernetes_provider_requires_kube_role_name(validator):
    auth = {k: v for k, v in KUBERNETES_AUTH.items() if k != "kubeRoleName"}
    assert not validator.is_valid(instance(auth))


def test_kubernetes_provider_requires_secret_engine(validator):
    auth = {k: v for k, v in KUBERNETES_AUTH.items() if k != "secretEngine"}
    assert not validator.is_valid(instance(auth))


@pytest.mark.parametrize(
    "extra",
    [
        {"roleID": SECRET},
        {"secretID": SECRET},
        {"roleID": SECRET, "secretID": SECRET},
        {"token": SECRET},
    ],
)
def test_kubernetes_provider_rejects_stored_credentials(validator, extra):
    assert not validator.is_valid(instance({**KUBERNETES_AUTH, **extra}))


def test_unknown_provider_invalid(validator):
    assert not validator.is_valid(instance({**KUBERNETES_AUTH, "provider": "jwt"}))

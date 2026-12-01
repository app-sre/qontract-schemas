import pytest
from utils import get_schema_object_validator


BASE_INSTANCE = {
    "$schema": "/vault-config/instance-1.yml",
    "labels": {"service": "vault-ent.stage.appsre.devshiftusgov.com"},
    "name": "vault-ent-stage",
    "description": "Vault Enterprise staging instance",
    "address": "https://vault-ent.stage.appsre.devshiftusgov.com",
    "auth": {
        "provider": "approle",
        "kubeRoleName": "vault-manager",
        "secretEngine": "kv_v2",
        "roleID": {
            "path": "osd-fedramp/creds/vault-manager-enterprise-stage",
            "field": "role_id",
        },
        "secretID": {
            "path": "osd-fedramp/creds/vault-manager-enterprise-stage",
            "field": "secret_id",
        },
    },
}


def test_vault_instance_without_namespace_is_valid(schemas):
    validator = get_schema_object_validator(schemas, "/vault-config/instance-1.yml")
    assert validator.is_valid(BASE_INSTANCE)


@pytest.mark.parametrize(
    "namespace",
    [
        "admin",
        "admin/team-a",
        "admin/system",
        "ns_admin",
        "admin/sub.ns-1",
    ],
)
def test_vault_instance_valid_namespaces(schemas, namespace):
    validator = get_schema_object_validator(schemas, "/vault-config/instance-1.yml")
    instance = {**BASE_INSTANCE, "namespace": namespace}
    assert validator.is_valid(instance)


@pytest.mark.parametrize(
    "namespace",
    [
        "",
        "/admin",
        "admin/",
        "admin//team",
        "admin team",
        "root",
        "sys",
        "admin/sys",
        "auth/custom",
        "identity",
        123,
    ],
)
def test_vault_instance_invalid_namespaces(schemas, namespace):
    validator = get_schema_object_validator(schemas, "/vault-config/instance-1.yml")
    instance = {**BASE_INSTANCE, "namespace": namespace}
    assert not validator.is_valid(instance)

import pytest
from jsonschema import Draft6Validator, RefResolver
from utils import get_schema_object_validator


def get_common_def_validator(schemas, definition_name: str) -> Draft6Validator:
    resolver = RefResolver("/common-1.json", schemas["/common-1.json"], store=schemas)
    return Draft6Validator(
        {"$ref": f"/common-1.json#/definitions/{definition_name}"},
        resolver=resolver,
    )


METADATA_OMITTED = object()


@pytest.mark.parametrize(
    "metadata,expected_valid",
    [
        pytest.param(METADATA_OMITTED, True, id="metadata-omitted"),
        pytest.param(
            {
                "rotationRing": "outer",
                "credentialType": "saas-token",
            },
            True,
            id="partial-metadata",
        ),
        pytest.param(
            {
                "owner": "rosa-sre",
                "rotationRing": "outer",
                "credentialType": "aws-iam-key",
                "producer": "erv2",
                "pickupMode": "qontract-recycle",
            },
            True,
            id="full-metadata",
        ),
        pytest.param(
            {
                "rotationRing": "unknown",
                "credentialType": "other",
                "producer": "unknown",
                "pickupMode": "other",
            },
            True,
            id="other-and-unknown",
        ),
        pytest.param(
            {"rotationRing": "p1"},
            False,
            id="invalid-rotation-ring",
        ),
        pytest.param(
            {"producer": "unknown-system"},
            False,
            id="invalid-producer",
        ),
        pytest.param(
            {"unexpectedKey": "value"},
            False,
            id="additional-property",
        ),
    ],
)
def test_vault_secret_metadata_contract(schemas, metadata, expected_valid):
    openshift_resource = {
        "provider": "vault-secret",
        "path": "rosa-sre/apps/prod/route53-creds",
        "version": 4,
    }
    common_vault_secret = {
        "path": "app-sre-v2/creds/gcp/gcr-push",
        "field": "token",
        "version": 2,
    }
    if metadata is not METADATA_OMITTED:
        openshift_resource["metadata"] = metadata
        common_vault_secret["metadata"] = metadata

    openshift_validator = get_schema_object_validator(
        schemas, "/openshift/openshift-resource-vault-secret-1.yml"
    )
    common_validator = get_common_def_validator(schemas, "vaultSecret")

    assert openshift_validator.is_valid(openshift_resource) is expected_valid
    assert common_validator.is_valid(common_vault_secret) is expected_valid


def test_secret_metadata_is_owned_by_parent_schemas(schemas):
    common_schema = schemas["/common-1.json"]
    openshift_schema = schemas[
        "/openshift/openshift-resource-vault-secret-1.yml"
    ]

    assert "secretMetadata" not in common_schema["definitions"]

    common_metadata = common_schema["definitions"]["vaultSecret"]["properties"][
        "metadata"
    ]
    openshift_metadata = openshift_schema["properties"]["metadata"]

    assert "$ref" not in common_metadata
    assert "$ref" not in openshift_metadata
    assert common_metadata["type"] == openshift_metadata["type"] == "object"
    assert common_metadata["additionalProperties"] is False
    assert openshift_metadata["additionalProperties"] is False
    assert common_metadata["properties"] == openshift_metadata["properties"]

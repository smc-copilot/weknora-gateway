"""A stale operator file cannot roll back an employee's credential."""

import json
from pathlib import Path

import pytest
from test_modules import CONFIG, STAFF, _refresh_policy
from test_modules import manager as _manager

from wkg.infrastructure.database import restrict_private

manager = _manager


@pytest.fixture
def configured(manager, tmp_path):
    call, fake, _, _, row, policy = manager
    env = Path(policy).with_name("ops.env")
    key = tmp_path / "employee.key"
    key.write_text(CONFIG["api_key"])
    restrict_private(key)
    _refresh_policy(policy, row, key)
    env.write_text(
        env.read_text()
        + "MODEL_EMBEDDING_DIMENSION=1024\n"
        + 'MODEL_EMBEDDING_CONFIG={"text_as_messages":true}\n'
    )
    assert call("/models/configure", CONFIG).json()["code"] == "CONFIGURED"
    fake.mutations.clear()
    env.write_text(env.read_text().replace("MODEL_RERANK=rerank", "MODEL_RERANK=rerank2"))
    return call, fake, policy, env, key


def refresh(call):
    return call("/models/refresh", {**STAFF, "op_id": "refresh-next"}).json()


def test_stale_file_cannot_undo_rotation(configured):
    call, fake, _, _, _ = configured
    assert call(
        "/models/configure", dict(CONFIG, revision=2, op_id="rotate", api_key="replaced")
    ).json()["complete"]
    fake.mutations.clear()
    assert refresh(call)["code"] == "MODEL_CREDENTIAL_CONFLICT"
    assert not fake.mutations and set(fake.tokens.values()) == {"replaced"}


def test_profile_cannot_target_another_subject(configured):
    call, fake, policy, _, key = configured
    _refresh_policy(policy, json.loads(policy.read_text())["clients"][0], key, subject="s2")
    assert refresh(call)["code"] == "BINDING_CONFLICT"
    assert not fake.mutations


def test_refresh_resumes_incomplete_revision(configured):
    call, fake, *_ = configured
    initial = set(fake.tokens)
    fake.fail_rotation = True
    assert not refresh(call)["complete"]
    assert call("/models/status", STAFF).json()["code"] == "CONFIGURING"
    result = refresh(call)
    assert result["code"] == "CONFIGURED" and result["revision"] == 2
    assert result["confirmed_defaults"] == 4 and set(fake.tokens) == initial
    n = len(fake.mutations)
    assert refresh(call)["replayed"] and len(fake.mutations) == n
    # Unchanged roles are verified without resending secrets.
    changed = next(x["id"] for x in fake.models["701"].values() if x["name"] == "rerank2")
    assert all(path.startswith("models/" + changed) for _, _, path in fake.mutations)


def test_refresh_changes_validated_embedding_compat_in_place(configured):
    call, fake, _, env, _ = configured
    before = set(fake.tokens)
    env.write_text(env.read_text().replace("true}", "false}"))
    assert refresh(call)["code"] == "CONFIGURED"
    assert set(fake.tokens) == before
    emb = next(x for x in fake.models["701"].values() if x["type"] == "Embedding")
    assert emb["parameters"]["spec"] == {"compat": {"text_as_messages": False}}


def test_late_slot_drift_prevents_all_writes(configured):
    call, fake, *_ = configured
    list(fake.models["701"].values())[-1]["parameters"]["custom_headers"] = {"untrusted": "routing"}
    assert refresh(call)["code"] == "MODEL_DRIFT"
    assert fake.mutations == []


def test_shared_vision_can_split_and_reuse_remaining_ids(configured):
    call, fake, _, env, _ = configured
    ids = dict(fake.defaults["701"])
    assert ids["chat_model_id"] == ids["vlm_model_id"]
    env.write_text(env.read_text().replace("MODEL_VISION=chat", "MODEL_VISION=vision-only"))
    result = refresh(call)
    assert result["code"] == "CONFIGURED" and result["confirmed_defaults"] == 4
    updated = fake.defaults["701"]
    assert len(fake.models["701"]) == 4 and updated["vlm_model_id"] != ids["vlm_model_id"]
    assert all(ids[k] == updated[k] for k in ids if k != "vlm_model_id")
    assert refresh(call)["replayed"]


def test_interrupted_preupgrade_refresh_resumes_with_old_checkpoint(configured):
    from wkg.infrastructure.database import db

    call, fake, *_ = configured
    fake.fail_rotation = True
    assert not refresh(call)["complete"]
    with db() as c:
        assert (
            c.execute("""UPDATE model_rollouts SET progress=progress-'previous_specs'
            WHERE operation_id='refresh-next' AND state='CONFIGURING'""").rowcount
            == 1
        )
    assert refresh(call)["code"] == "CONFIGURED"

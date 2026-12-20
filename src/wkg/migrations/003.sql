CREATE TABLE workspace_ops(
    operation_id text PRIMARY KEY,
    instance_id text NOT NULL,
    user_id text NOT NULL,
    space_ref text NOT NULL,
    purpose text NOT NULL,
    stage text NOT NULL,
    key_id text,
    candidate_ref text,
    connection_id text,
    remote_ref text,
    created timestamptz NOT NULL DEFAULT now(),
    updated timestamptz NOT NULL DEFAULT now(),
    UNIQUE(instance_id, user_id, space_ref, purpose)
);
INSERT INTO schema_upgrades(version) VALUES (3);

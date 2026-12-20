-- Workspace model operations and attribution. No API keys or prices.
CREATE TABLE model_rollouts(
 instance_id text NOT NULL, space_ref text NOT NULL,
 revision bigint NOT NULL CHECK(revision>0), user_id text NOT NULL, subject_id text NOT NULL,
 billing_ref text NOT NULL, allocation_ref text NOT NULL, operation_id text NOT NULL UNIQUE,
 fingerprint text NOT NULL, credential_tag text NOT NULL,
 state text NOT NULL CHECK(state IN ('CONFIGURING','CONFIGURED','DRIFT')),
 progress jsonb NOT NULL, updated timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (instance_id, space_ref, revision)
);
CREATE INDEX model_credentials_by_tag ON model_rollouts(credential_tag);
CREATE TABLE usage_routes(
 connection_id text NOT NULL REFERENCES connections, connection_version bigint NOT NULL,
 subject_id text NOT NULL REFERENCES subjects, revision bigint NOT NULL CHECK(revision>=0),
 billing_ref text NOT NULL, allocation_ref text NOT NULL,
 evidence_ref text NOT NULL, confirmed_by text NOT NULL, confirmed_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(connection_id,subject_id,connection_version,revision)
);
CREATE TABLE resource_operations(
 op text PRIMARY KEY, actor text NOT NULL, fingerprint text NOT NULL,
 status text NOT NULL, result jsonb NOT NULL DEFAULT '{}', updated timestamptz NOT NULL DEFAULT now()
);
INSERT INTO schema_upgrades(version) VALUES (5);

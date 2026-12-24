ALTER TABLE grants ADD COLUMN scope_kind text NOT NULL DEFAULT 'legacy'
 CHECK (scope_kind IN ('legacy','employee_dynamic'));
ALTER TABLE grants ADD CONSTRAINT employee_no_default
 CHECK (scope_kind <> 'employee_dynamic' OR default_kb IS NULL);

CREATE TABLE employee_grant_binding (
 grant_id text PRIMARY KEY REFERENCES grants(id) ON DELETE CASCADE,
 instance_id text NOT NULL,
 space_ref text NOT NULL,
 upstream_user_id text NOT NULL,
 version bigint NOT NULL CHECK (version > 0)
);
CREATE INDEX employee_target ON employee_grant_binding(instance_id,space_ref,upstream_user_id);
INSERT INTO schema_upgrades(version) VALUES (7);

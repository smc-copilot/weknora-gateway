-- Preserve historical references only. Never consulted by application code.
-- Applied by schema() in a single transaction with its version and shape update.
LOCK TABLE usage_routes, model_rollouts IN ACCESS EXCLUSIVE MODE;
CREATE TABLE legacy_005_archive (
 origin text NOT NULL CHECK (origin IN ('route', 'model_refs')),
 payload jsonb NOT NULL
);
REVOKE ALL ON TABLE legacy_005_archive FROM PUBLIC;
INSERT INTO legacy_005_archive(origin, payload)
 SELECT 'route', to_jsonb(r) FROM usage_routes r;
INSERT INTO legacy_005_archive(origin, payload)
 SELECT 'model_refs', jsonb_build_object(
  'instance_id', instance_id, 'space_ref', space_ref, 'revision', revision,
  'billing_ref', billing_ref, 'allocation_ref', allocation_ref)
 FROM model_rollouts;
DROP TABLE usage_routes;
ALTER TABLE model_rollouts DROP COLUMN billing_ref, DROP COLUMN allocation_ref;
INSERT INTO schema_upgrades(version) VALUES (6);

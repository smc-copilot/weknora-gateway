ALTER TABLE workspace_ops ADD COLUMN version bigint NOT NULL DEFAULT 1;
INSERT INTO schema_upgrades(version) VALUES (4);

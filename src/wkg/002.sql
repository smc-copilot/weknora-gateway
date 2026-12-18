CREATE TABLE schema_upgrades(
    version int PRIMARY KEY,
    applied_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO schema_upgrades(version) VALUES (2);

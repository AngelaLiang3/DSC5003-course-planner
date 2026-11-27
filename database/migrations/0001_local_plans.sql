ALTER TABLE plan ADD COLUMN owner_id INTEGER REFERENCES demo_profile(owner_id);
ALTER TABLE plan ADD COLUMN term_id INTEGER REFERENCES academic_term(term_id);

CREATE INDEX idx_plan_owner_term ON plan (owner_id, term_id);

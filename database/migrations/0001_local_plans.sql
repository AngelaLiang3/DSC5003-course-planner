ALTER TABLE plan ADD COLUMN owner_id INTEGER REFERENCES app_user(user_id) ON DELETE RESTRICT;
ALTER TABLE plan ADD COLUMN term_id INTEGER REFERENCES academic_term(term_id);

CREATE INDEX idx_plan_owner_term ON plan (owner_id, term_id);

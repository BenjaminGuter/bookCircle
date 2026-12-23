-- Auch für Volumes geeignet, auf denen die Tabelle bereits manuell angelegt wurde.
CREATE TABLE IF NOT EXISTS identity.sessions (
    token_digest text PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES identity.users (id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);

CREATE TABLE IF NOT EXISTS uzivatele (
    id            INTEGER PRIMARY KEY,
    jmeno         TEXT NOT NULL,
    prijmeni      TEXT NOT NULL,
    email         TEXT NOT NULL COLLATE NOCASE UNIQUE,
    nickname      TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user'
                  CHECK (role IN ('user', 'admin')),
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    name            VARCHAR(255) NOT NULL,
    role            VARCHAR(50)  DEFAULT 'user',
    avatar          TEXT,
    language        VARCHAR(10)  DEFAULT 'fr',
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS consultations (
    id                SERIAL PRIMARY KEY,
    user_id           INTEGER REFERENCES users(id) ON DELETE SET NULL,
    crop              VARCHAR(100) NOT NULL,
    environment       VARCHAR(100) NOT NULL,
    location          TEXT,
    image_path        TEXT,
    user_notes        TEXT NOT NULL,
    image_description TEXT,
    question          TEXT NOT NULL,
    answer            TEXT NOT NULL,
    model_name        VARCHAR(100) NOT NULL,
    pdf_path          TEXT,
    language          VARCHAR(10) DEFAULT 'fr',
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

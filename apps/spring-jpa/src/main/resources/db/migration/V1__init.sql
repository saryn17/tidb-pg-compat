CREATE TYPE r2app_priority AS ENUM ('low', 'medium', 'high');

CREATE TABLE r2app_account (
  id      BIGINT PRIMARY KEY,
  owner   TEXT NOT NULL,
  balance BIGINT NOT NULL,
  version BIGINT NOT NULL DEFAULT 0
);

CREATE TABLE r2app_member (
  id       BIGINT PRIMARY KEY,
  email    TEXT NOT NULL CONSTRAINT r2app_member_email_key UNIQUE,
  nickname TEXT CONSTRAINT r2app_member_nickname_key UNIQUE,
  age      INT CONSTRAINT r2app_member_age_check CHECK (age >= 0)
);

CREATE TABLE r2app_task (
  id       BIGINT PRIMARY KEY,
  title    TEXT NOT NULL,
  priority r2app_priority NOT NULL,
  deleted_at TIMESTAMP
);

CREATE UNIQUE INDEX r2app_task_title_live ON r2app_task (title) WHERE deleted_at IS NULL;

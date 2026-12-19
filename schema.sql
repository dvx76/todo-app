-- Create the tables for the Todo API in a new, empty database.
-- Run once (from the lesson folder):  psql -d todo -f schema.sql
-- Database from lesson 6?  Run ../les7/migrate_tags.sql instead.

CREATE TABLE IF NOT EXISTS todo (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title       varchar(200) NOT NULL,
    description varchar(2000),
    due_date    date,
    completed   boolean NOT NULL DEFAULT false,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tag (
    id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS todo_tag (
    todo_id integer NOT NULL REFERENCES todo (id) ON DELETE CASCADE,
    tag_id  integer NOT NULL REFERENCES tag (id) ON DELETE CASCADE,
    PRIMARY KEY (todo_id, tag_id)
);

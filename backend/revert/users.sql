-- Revert edu-blog:users from sqlite

BEGIN;

DROP TABLE users;

COMMIT;
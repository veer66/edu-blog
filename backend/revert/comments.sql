-- Revert edu-blog:comments from sqlite

BEGIN;

DROP TABLE comments;

COMMIT;
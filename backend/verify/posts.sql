-- Verify edu-blog:posts on sqlite

BEGIN;

SELECT id, title, content, author, created_at, updated_at
FROM posts
WHERE 1=0;

ROLLBACK;

-- Verify edu-blog:comments on sqlite

BEGIN;

SELECT id, post_id, content, author, created_at, updated_at 
FROM comments 
WHERE FALSE;

ROLLBACK;
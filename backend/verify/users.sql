-- Verify edu-blog:users on sqlite

BEGIN;

SELECT id, username, email, password_hash, created_at, updated_at 
FROM users 
WHERE FALSE;

ROLLBACK;
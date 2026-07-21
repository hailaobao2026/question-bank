SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci;
USE question_bank;

UPDATE user
SET password_hash = '!PASSWORD_NOT_INITIALIZED!'
WHERE username IN ('admin', 'manager', 'student')
  AND password_hash = '490477d7f9d7d8e0a10460664a4e020d';

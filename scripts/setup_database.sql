-- Run once as a MySQL administrator (for example: mysql -u root -p < scripts/setup_database.sql)

CREATE DATABASE IF NOT EXISTS biblio
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- Recommended: give the application its own account instead of root.
-- Replace the placeholder password, then put the same user and password in DATABASE_URL in .env.
-- CREATE USER IF NOT EXISTS 'biblio_app'@'localhost' IDENTIFIED BY 'CHANGE_ME_STRONG_PASSWORD';
-- GRANT ALL PRIVILEGES ON biblio.* TO 'biblio_app'@'localhost';
-- FLUSH PRIVILEGES;

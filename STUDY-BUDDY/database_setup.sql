-- AI Study Buddy Database Schema
-- MySQL Database Setup for Flashcard Storage

-- Create database
CREATE DATABASE IF NOT EXISTS study_buddy;
USE study_buddy;

-- Users table with enhanced authentication
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    is_verified BOOLEAN DEFAULT FALSE,
    verification_token VARCHAR(255),
    reset_token VARCHAR(255),
    reset_token_expires TIMESTAMP NULL,
    subscription_tier ENUM('free', 'premium', 'pro') DEFAULT 'free',
    subscription_expires TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_username (username),
    INDEX idx_verification_token (verification_token)
);

-- Payment transactions table
CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    transaction_id VARCHAR(255) UNIQUE NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'KES',
    payment_method VARCHAR(50),
    status ENUM('pending', 'completed', 'failed', 'cancelled') DEFAULT 'pending',
    subscription_tier ENUM('premium', 'pro') NOT NULL,
    intasend_reference VARCHAR(255),
    payment_data JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_transaction_id (transaction_id),
    INDEX idx_status (status)
);

-- User sessions table
CREATE TABLE IF NOT EXISTS user_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_session_token (session_token),
    INDEX idx_expires_at (expires_at)
);

-- Flashcard sets table
CREATE TABLE IF NOT EXISTS flashcard_sets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_created_at (created_at)
);

-- Individual flashcards table
CREATE TABLE IF NOT EXISTS flashcards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    set_id INT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    difficulty_level ENUM('easy', 'medium', 'hard') DEFAULT 'medium',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (set_id) REFERENCES flashcard_sets(id) ON DELETE CASCADE,
    INDEX idx_set_id (set_id),
    INDEX idx_difficulty (difficulty_level)
);

-- Study sessions table (for tracking progress)
CREATE TABLE IF NOT EXISTS study_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    set_id INT NOT NULL,
    cards_studied INT DEFAULT 0,
    correct_answers INT DEFAULT 0,
    session_duration INT DEFAULT 0, -- in seconds
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (set_id) REFERENCES flashcard_sets(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_set_id (set_id),
    INDEX idx_started_at (started_at)
);

-- Card performance tracking
CREATE TABLE IF NOT EXISTS card_performance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    card_id INT NOT NULL,
    is_correct BOOLEAN NOT NULL,
    response_time INT, -- in milliseconds
    studied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (card_id) REFERENCES flashcards(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_card_id (card_id),
    INDEX idx_studied_at (studied_at)
);

-- Insert sample data for testing
INSERT INTO flashcard_sets (title, description) VALUES 
('Sample Biology Set', 'Basic biology concepts for beginners'),
('Sample History Set', 'Important historical events and dates'),
('Sample Math Set', 'Fundamental mathematical concepts');

-- Insert sample flashcards
INSERT INTO flashcards (set_id, question, answer, difficulty_level) VALUES 
(1, 'What is photosynthesis?', 'Photosynthesis is the process by which plants convert light energy into chemical energy using chlorophyll.', 'medium'),
(1, 'What are the two main stages of photosynthesis?', 'The two main stages are the light-dependent reactions and the Calvin cycle (light-independent reactions).', 'hard'),
(1, 'Where does photosynthesis occur in plant cells?', 'Photosynthesis occurs in the chloroplasts of plant cells.', 'easy'),

(2, 'When did World War II end?', 'World War II ended on September 2, 1945, with the formal surrender of Japan.', 'medium'),
(2, 'Who was the leader of Nazi Germany during WWII?', 'Adolf Hitler was the leader of Nazi Germany during World War II.', 'easy'),
(2, 'What was the Holocaust?', 'The Holocaust was the systematic persecution and murder of six million Jews and millions of others by Nazi Germany.', 'hard'),

(3, 'What is the Pythagorean theorem?', 'The Pythagorean theorem states that in a right triangle, a² + b² = c², where c is the hypotenuse.', 'medium'),
(3, 'What is the derivative of x²?', 'The derivative of x² is 2x.', 'medium'),
(3, 'What is the value of π (pi) to two decimal places?', 'The value of π is approximately 3.14.', 'easy');

-- Create views for easier querying
CREATE VIEW flashcard_set_summary AS
SELECT 
    fs.id,
    fs.title,
    fs.description,
    fs.created_at,
    COUNT(f.id) as card_count,
    AVG(CASE f.difficulty_level 
        WHEN 'easy' THEN 1 
        WHEN 'medium' THEN 2 
        WHEN 'hard' THEN 3 
    END) as avg_difficulty
FROM flashcard_sets fs
LEFT JOIN flashcards f ON fs.id = f.set_id
GROUP BY fs.id, fs.title, fs.description, fs.created_at;

-- Create stored procedure for generating flashcards
DELIMITER //
CREATE PROCEDURE GetFlashcardsBySet(IN set_id INT)
BEGIN
    SELECT 
        f.id,
        f.question,
        f.answer,
        f.difficulty_level,
        f.created_at
    FROM flashcards f
    WHERE f.set_id = set_id
    ORDER BY f.created_at;
END //
DELIMITER ;

-- Create stored procedure for user statistics
DELIMITER //
CREATE PROCEDURE GetUserStats(IN user_id INT)
BEGIN
    SELECT 
        COUNT(DISTINCT fs.id) as total_sets,
        COUNT(f.id) as total_cards,
        COUNT(ss.id) as total_sessions,
        AVG(ss.correct_answers / NULLIF(ss.cards_studied, 0)) as avg_accuracy
    FROM users u
    LEFT JOIN flashcard_sets fs ON u.id = fs.user_id
    LEFT JOIN flashcards f ON fs.id = f.set_id
    LEFT JOIN study_sessions ss ON u.id = ss.user_id
    WHERE u.id = user_id;
END //
DELIMITER ;

-- Grant permissions (adjust as needed for your setup)
-- GRANT ALL PRIVILEGES ON study_buddy.* TO 'study_buddy_user'@'localhost' IDENTIFIED BY 'your_password';
-- FLUSH PRIVILEGES;

-- Show created tables
SHOW TABLES;

-- Show sample data
SELECT 'Flashcard Sets:' as info;
SELECT * FROM flashcard_set_summary;

SELECT 'Sample Flashcards:' as info;
SELECT fs.title, f.question, f.answer, f.difficulty_level 
FROM flashcard_sets fs 
JOIN flashcards f ON fs.id = f.set_id 
LIMIT 5;



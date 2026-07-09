-- ==========================
-- USERS TABLE
-- ==========================

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================
-- INTERVIEWS TABLE
-- ==========================

CREATE TABLE interviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    role VARCHAR(100) NOT NULL,
    experience VARCHAR(50),
    total_questions INT,
    score DECIMAL(5,2),
    strengths TEXT,
    weaknesses TEXT,
    suggestions TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ==========================
-- QUESTIONS TABLE
-- ==========================

CREATE TABLE questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    interview_id INT NOT NULL,
    question TEXT NOT NULL,
    answer LONGTEXT,
    evaluation TEXT,
    marks DECIMAL(5,2),

    FOREIGN KEY (interview_id) REFERENCES interviews(id)
);
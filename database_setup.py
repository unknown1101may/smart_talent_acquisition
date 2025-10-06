import sqlite3
from datetime import datetime

def create_database():
    """
    Creates the SQLite3 database for Smart Talent Acquisition System
    """
    # Connect to database (creates if doesn't exist)
    conn = sqlite3.connect('campus_recruitment.db')
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON")
    
    # 1. Students/Candidates Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        email VARCHAR(255) UNIQUE NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        full_name VARCHAR(255) NOT NULL,
        college_name VARCHAR(255),
        degree VARCHAR(100),
        branch VARCHAR(100),
        cgpa FLOAT,
        graduation_year INTEGER,
        phone VARCHAR(15),
        resume_path VARCHAR(500),
        profile_photo VARCHAR(500),
        linkedin_url VARCHAR(500),
        github_url VARCHAR(500),
        career_preferences TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 2. Skills Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS skills (
        skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
        skill_name VARCHAR(100) UNIQUE NOT NULL,
        category VARCHAR(50)
    )
    ''')
    
    # 3. Student Skills (Many-to-Many relationship)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS student_skills (
        student_skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        skill_id INTEGER NOT NULL,
        proficiency_level VARCHAR(50),
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (skill_id) REFERENCES skills(skill_id) ON DELETE CASCADE,
        UNIQUE(student_id, skill_id)
    )
    ''')
    
    # 4. Recruiters/Companies Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS recruiters (
        recruiter_id INTEGER PRIMARY KEY AUTOINCREMENT,
        email VARCHAR(255) UNIQUE NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        company_name VARCHAR(255) NOT NULL,
        company_website VARCHAR(500),
        recruiter_name VARCHAR(255),
        designation VARCHAR(100),
        phone VARCHAR(15),
        company_logo VARCHAR(500),
        industry VARCHAR(100),
        company_size VARCHAR(50),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 5. Job Postings Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS job_postings (
        job_id INTEGER PRIMARY KEY AUTOINCREMENT,
        recruiter_id INTEGER NOT NULL,
        job_title VARCHAR(255) NOT NULL,
        job_description TEXT,
        job_type VARCHAR(50),
        location VARCHAR(255),
        salary_range VARCHAR(100),
        experience_required VARCHAR(100),
        eligibility_criteria TEXT,
        application_deadline DATE,
        number_of_positions INTEGER,
        status VARCHAR(50) DEFAULT 'Active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (recruiter_id) REFERENCES recruiters(recruiter_id) ON DELETE CASCADE
    )
    ''')
    
    # 6. Job Required Skills (Many-to-Many)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS job_required_skills (
        job_skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER NOT NULL,
        skill_id INTEGER NOT NULL,
        importance_level VARCHAR(50),
        FOREIGN KEY (job_id) REFERENCES job_postings(job_id) ON DELETE CASCADE,
        FOREIGN KEY (skill_id) REFERENCES skills(skill_id) ON DELETE CASCADE,
        UNIQUE(job_id, skill_id)
    )
    ''')
    
    # 7. Applications Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS applications (
        application_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        job_id INTEGER NOT NULL,
        application_status VARCHAR(50) DEFAULT 'Submitted',
        cover_letter TEXT,
        matching_score FLOAT,
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (job_id) REFERENCES job_postings(job_id) ON DELETE CASCADE,
        UNIQUE(student_id, job_id)
    )
    ''')
    
    # 8. Assessments Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS assessments (
        assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER NOT NULL,
        assessment_name VARCHAR(255) NOT NULL,
        assessment_type VARCHAR(50),
        duration_minutes INTEGER,
        total_marks INTEGER,
        passing_marks INTEGER,
        instructions TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_postings(job_id) ON DELETE CASCADE
    )
    ''')
    
    # 9. Student Assessments (Results)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS student_assessments (
        student_assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER NOT NULL,
        assessment_id INTEGER NOT NULL,
        score FLOAT,
        status VARCHAR(50) DEFAULT 'Pending',
        started_at TIMESTAMP,
        completed_at TIMESTAMP,
        FOREIGN KEY (application_id) REFERENCES applications(application_id) ON DELETE CASCADE,
        FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE CASCADE,
        UNIQUE(application_id, assessment_id)
    )
    ''')
    
    # 10. Interviews Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS interviews (
        interview_id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER NOT NULL,
        interview_type VARCHAR(50),
        interview_mode VARCHAR(50),
        scheduled_datetime TIMESTAMP,
        duration_minutes INTEGER,
        interview_link VARCHAR(500),
        interviewer_name VARCHAR(255),
        status VARCHAR(50) DEFAULT 'Scheduled',
        feedback TEXT,
        rating INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (application_id) REFERENCES applications(application_id) ON DELETE CASCADE
    )
    ''')
    
    # 11. Activity Logs (for analytics)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS activity_logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_type VARCHAR(50),
        user_id INTEGER,
        action VARCHAR(255),
        details TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 12. Work Experience Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS work_experience (
        experience_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        job_title VARCHAR(255),
        company_name VARCHAR(255),
        location VARCHAR(255),
        start_date DATE,
        end_date DATE,
        is_current BOOLEAN DEFAULT 0,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    )
    ''')
    
    # 13. Projects Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS projects (
        project_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        project_name VARCHAR(255),
        description TEXT,
        technologies_used TEXT,
        project_url VARCHAR(500),
        github_url VARCHAR(500),
        start_date DATE,
        end_date DATE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    )
    ''')
    
    # 14. Certifications Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS certifications (
        certification_id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        certification_name VARCHAR(255),
        issuing_organization VARCHAR(255),
        issue_date DATE,
        expiry_date DATE,
        credential_id VARCHAR(255),
        credential_url VARCHAR(500),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
    )
    ''')
    
    # Create indexes for faster queries
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_email ON students(email)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_recruiter_email ON recruiters(email)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_application_status ON applications(application_status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_job_status ON job_postings(status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_skills ON student_skills(student_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_work_exp ON work_experience(student_id)')
    
    # Commit changes and close
    conn.commit()
    print("✅ Database created successfully!")
    print("📊 Tables created:")
    
    # List all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    for table in tables:
        print(f"   - {table[0]}")
    
    conn.close()

def insert_sample_data():
    """
    Insert sample data for testing
    """
    conn = sqlite3.connect('campus_recruitment.db')
    cursor = conn.cursor()
    
    # Sample skills
    skills_data = [
        ('Python', 'Programming'),
        ('Java', 'Programming'),
        ('JavaScript', 'Programming'),
        ('React', 'Frontend'),
        ('SQL', 'Database'),
        ('Machine Learning', 'AI/ML'),
        ('Communication', 'Soft Skill'),
        ('Problem Solving', 'Soft Skill'),
    ]
    
    cursor.executemany('INSERT OR IGNORE INTO skills (skill_name, category) VALUES (?, ?)', skills_data)
    
    conn.commit()
    print("\n✅ Sample data inserted successfully!")
    conn.close()

if __name__ == "__main__":
    create_database()
    insert_sample_data()
    print("\n🎉 Database setup complete! You can now use 'campus_recruitment.db'")
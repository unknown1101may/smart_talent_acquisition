import sqlite3
from contextlib import contextmanager
from datetime import datetime
import hashlib

DATABASE_NAME = 'campus_recruitment.db'

@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def hash_password(password):
    """Simple password hashing (use bcrypt in production)"""
    return hashlib.sha256(password.encode()).hexdigest()

# ============= STUDENT OPERATIONS =============

def create_student(email, password, full_name, college_name, degree, branch, cgpa, graduation_year):
    """Create a new student account"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        password_hash = hash_password(password)
        
        cursor.execute('''
            INSERT INTO students (email, password_hash, full_name, college_name, 
                                degree, branch, cgpa, graduation_year)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (email, password_hash, full_name, college_name, degree, branch, cgpa, graduation_year))
        
        return cursor.lastrowid

def get_student_by_email(email):
    """Retrieve student by email"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM students WHERE email = ?', (email,))
        return dict(cursor.fetchone()) if cursor.fetchone() else None

def update_student_profile(student_id, **kwargs):
    """Update student profile"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Build dynamic update query
        fields = ', '.join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [student_id]
        
        cursor.execute(f'''
            UPDATE students 
            SET {fields}, updated_at = CURRENT_TIMESTAMP
            WHERE student_id = ?
        ''', values)

def add_student_skill(student_id, skill_name, proficiency_level):
    """Add skill to student profile"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Get or create skill
        cursor.execute('SELECT skill_id FROM skills WHERE skill_name = ?', (skill_name,))
        result = cursor.fetchone()
        
        if result:
            skill_id = result[0]
        else:
            cursor.execute('INSERT INTO skills (skill_name) VALUES (?)', (skill_name,))
            skill_id = cursor.lastrowid
        
        # Add to student_skills
        cursor.execute('''
            INSERT OR REPLACE INTO student_skills (student_id, skill_id, proficiency_level)
            VALUES (?, ?, ?)
        ''', (student_id, skill_id, proficiency_level))

# ============= RECRUITER OPERATIONS =============

def create_recruiter(email, password, company_name, recruiter_name, designation):
    """Create a new recruiter account"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        password_hash = hash_password(password)
        
        cursor.execute('''
            INSERT INTO recruiters (email, password_hash, company_name, 
                                  recruiter_name, designation)
            VALUES (?, ?, ?, ?, ?)
        ''', (email, password_hash, company_name, recruiter_name, designation))
        
        return cursor.lastrowid

def get_recruiter_by_email(email):
    """Retrieve recruiter by email"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM recruiters WHERE email = ?', (email,))
        row = cursor.fetchone()
        return dict(row) if row else None

# ============= JOB POSTING OPERATIONS =============

def create_job_posting(recruiter_id, job_title, job_description, job_type, 
                      location, salary_range, experience_required, 
                      application_deadline, number_of_positions):
    """Create a new job posting"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO job_postings (recruiter_id, job_title, job_description, 
                                    job_type, location, salary_range, 
                                    experience_required, application_deadline, 
                                    number_of_positions)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (recruiter_id, job_title, job_description, job_type, location, 
              salary_range, experience_required, application_deadline, number_of_positions))
        
        return cursor.lastrowid

def get_all_active_jobs():
    """Get all active job postings"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT j.*, r.company_name, r.company_logo
            FROM job_postings j
            JOIN recruiters r ON j.recruiter_id = r.recruiter_id
            WHERE j.status = 'Active'
            ORDER BY j.created_at DESC
        ''')
        return [dict(row) for row in cursor.fetchall()]

def get_job_by_id(job_id):
    """Get job posting by ID"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT j.*, r.company_name, r.company_website, r.company_logo
            FROM job_postings j
            JOIN recruiters r ON j.recruiter_id = r.recruiter_id
            WHERE j.job_id = ?
        ''', (job_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

# ============= APPLICATION OPERATIONS =============

def create_application(student_id, job_id, cover_letter=None):
    """Create a job application"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO applications (student_id, job_id, cover_letter)
            VALUES (?, ?, ?)
        ''', (student_id, job_id, cover_letter))
        
        return cursor.lastrowid

def get_student_applications(student_id):
    """Get all applications for a student"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a.*, j.job_title, j.job_type, j.location, 
                   r.company_name, r.company_logo
            FROM applications a
            JOIN job_postings j ON a.job_id = j.job_id
            JOIN recruiters r ON j.recruiter_id = r.recruiter_id
            WHERE a.student_id = ?
            ORDER BY a.applied_at DESC
        ''', (student_id,))
        return [dict(row) for row in cursor.fetchall()]

def get_job_applications(job_id):
    """Get all applications for a job"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a.*, s.full_name, s.email, s.cgpa, s.branch, 
                   s.graduation_year, s.resume_path
            FROM applications a
            JOIN students s ON a.student_id = s.student_id
            WHERE a.job_id = ?
            ORDER BY a.matching_score DESC, a.applied_at DESC
        ''', (job_id,))
        return [dict(row) for row in cursor.fetchall()]

def update_application_status(application_id, status):
    """Update application status"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE applications 
            SET application_status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE application_id = ?
        ''', (status, application_id))

# ============= ANALYTICS OPERATIONS =============

def get_dashboard_stats_student(student_id):
    """Get dashboard statistics for student"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Total applications
        cursor.execute('SELECT COUNT(*) FROM applications WHERE student_id = ?', (student_id,))
        total_applications = cursor.fetchone()[0]
        
        # Applications by status
        cursor.execute('''
            SELECT application_status, COUNT(*) as count
            FROM applications
            WHERE student_id = ?
            GROUP BY application_status
        ''', (student_id,))
        status_counts = {row[0]: row[1] for row in cursor.fetchall()}
        
        return {
            'total_applications': total_applications,
            'status_breakdown': status_counts
        }

def get_dashboard_stats_recruiter(recruiter_id):
    """Get dashboard statistics for recruiter"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Total jobs posted
        cursor.execute('SELECT COUNT(*) FROM job_postings WHERE recruiter_id = ?', (recruiter_id,))
        total_jobs = cursor.fetchone()[0]
        
        # Total applications received
        cursor.execute('''
            SELECT COUNT(*) FROM applications a
            JOIN job_postings j ON a.job_id = j.job_id
            WHERE j.recruiter_id = ?
        ''', (recruiter_id,))
        total_applications = cursor.fetchone()[0]
        
        return {
            'total_jobs': total_jobs,
            'total_applications': total_applications
        }

# ============= SEARCH & MATCHING =============

def search_students(skills=None, min_cgpa=None, branch=None, graduation_year=None):
    """Search students based on criteria"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        query = 'SELECT DISTINCT s.* FROM students s'
        conditions = []
        params = []
        
        if skills:
            query += '''
                JOIN student_skills ss ON s.student_id = ss.student_id
                JOIN skills sk ON ss.skill_id = sk.skill_id
            '''
            conditions.append('sk.skill_name IN ({})'.format(','.join('?' * len(skills))))
            params.extend(skills)
        
        if min_cgpa:
            conditions.append('s.cgpa >= ?')
            params.append(min_cgpa)
        
        if branch:
            conditions.append('s.branch = ?')
            params.append(branch)
        
        if graduation_year:
            conditions.append('s.graduation_year = ?')
            params.append(graduation_year)
        
        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

# ============= WORK EXPERIENCE OPERATIONS =============

def add_work_experience(student_id, job_title, company_name, location, 
                       start_date, end_date, is_current, description):
    """Add work experience for student"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO work_experience (student_id, job_title, company_name, 
                                        location, start_date, end_date, 
                                        is_current, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (student_id, job_title, company_name, location, 
              start_date, end_date, is_current, description))
        return cursor.lastrowid

def get_student_work_experience(student_id):
    """Get all work experience for a student"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM work_experience 
            WHERE student_id = ?
            ORDER BY is_current DESC, start_date DESC
        ''', (student_id,))
        return [dict(row) for row in cursor.fetchall()]

def get_student_projects(student_id):
    """Get all projects for a student"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM projects 
            WHERE student_id = ?
            ORDER BY start_date DESC
        ''', (student_id,))
        return [dict(row) for row in cursor.fetchall()]

def get_student_certifications(student_id):
    """Get all certifications for a student"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM certifications 
            WHERE student_id = ?
            ORDER BY issue_date DESC
        ''', (student_id,))
        return [dict(row) for row in cursor.fetchall()]
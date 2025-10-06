import streamlit as st
import sqlite3
import hashlib
from datetime import datetime
import random

# Page configuration
st.set_page_config(
    page_title="Smart Campus Recruitment",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Database helper functions
def get_db_connection():
    conn = sqlite3.connect('campus_recruitment.db')
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_login(email, password, user_type):
    conn = get_db_connection()
    cursor = conn.cursor()
    password_hash = hash_password(password)
    
    if user_type == "Student":
        cursor.execute('SELECT * FROM students WHERE email = ? AND password_hash = ?', 
                      (email, password_hash))
        user = cursor.fetchone()
        if user:
            return dict(user), "student"
    
    elif user_type == "Recruiter":
        cursor.execute('SELECT * FROM recruiters WHERE email = ? AND password_hash = ?', 
                      (email, password_hash))
        user = cursor.fetchone()
        if user:
            return dict(user), "recruiter"
    
    elif user_type == "Institute":
        if email == "admin@ccoew.ac.in" and password == "admin123":
            return {"email": email, "name": "CCOEW Admin"}, "institute"
    
    conn.close()
    return None, None

def get_student_skills(student_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT s.skill_name, ss.proficiency_level, s.category
        FROM student_skills ss
        JOIN skills s ON ss.skill_id = s.skill_id
        WHERE ss.student_id = ?
    ''', (student_id,))
    skills = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return skills

def get_recommended_jobs(student_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get student skills
    cursor.execute('''
        SELECT skill_id FROM student_skills WHERE student_id = ?
    ''', (student_id,))
    student_skill_ids = [row[0] for row in cursor.fetchall()]
    
    # Get jobs with matching skills
    cursor.execute('''
        SELECT DISTINCT j.*, r.company_name, r.company_logo, r.industry,
               COUNT(jrs.skill_id) as matching_skills
        FROM job_postings j
        JOIN recruiters r ON j.recruiter_id = r.recruiter_id
        LEFT JOIN job_required_skills jrs ON j.job_id = jrs.job_id
        WHERE j.status = 'Active' 
        AND (jrs.skill_id IN ({}) OR jrs.skill_id IS NULL)
        GROUP BY j.job_id
        ORDER BY matching_skills DESC, j.created_at DESC
        LIMIT 10
    '''.format(','.join('?' * len(student_skill_ids)) if student_skill_ids else 'NULL'), 
       student_skill_ids if student_skill_ids else [])
    
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jobs

def get_student_applications(student_id):
    conn = get_db_connection()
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
    applications = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return applications

def add_student_skill(student_id, skill_name, proficiency_level, category='Technical'):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if skill exists
    cursor.execute('SELECT skill_id FROM skills WHERE skill_name = ?', (skill_name,))
    result = cursor.fetchone()
    
    if result:
        skill_id = result[0]
    else:
        cursor.execute('INSERT INTO skills (skill_name, category) VALUES (?, ?)', 
                      (skill_name, category))
        skill_id = cursor.lastrowid
    
    # Add to student_skills
    try:
        cursor.execute('''
            INSERT INTO student_skills (student_id, skill_id, proficiency_level)
            VALUES (?, ?, ?)
        ''', (student_id, skill_id, proficiency_level))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def update_student_profile(student_id, **kwargs):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    fields = ', '.join([f"{k} = ?" for k in kwargs.keys()])
    values = list(kwargs.values()) + [student_id]
    
    cursor.execute(f'''
        UPDATE students 
        SET {fields}, updated_at = CURRENT_TIMESTAMP
        WHERE student_id = ?
    ''', values)
    
    conn.commit()
    conn.close()

# Initialize session state
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_type' not in st.session_state:
    st.session_state.user_type = None
if 'user_data' not in st.session_state:
    st.session_state.user_data = None
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'Dashboard'

# Custom CSS
st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .login-container {
        background: white;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        max-width: 450px;
        margin: 2rem auto;
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.5rem;
        border-radius: 5px;
        font-weight: bold;
        margin-top: 1rem;
    }
    .stButton>button:hover {
        background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
    }
    .job-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        margin-bottom: 1rem;
        border-left: 4px solid #667eea;
    }
    .skill-badge {
        display: inline-block;
        background: #667eea;
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        margin: 0.2rem;
        font-size: 0.9rem;
    }
    .status-pending {
        color: #f39c12;
        font-weight: bold;
    }
    .status-shortlisted {
        color: #27ae60;
        font-weight: bold;
    }
    .status-rejected {
        color: #e74c3c;
        font-weight: bold;
    }
    .status-interview {
        color: #3498db;
        font-weight: bold;
    }
    .profile-header {
        background: white;
        padding: 2rem;
        border-radius: 10px;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
    }
    </style>
""", unsafe_allow_html=True)

# Logout function
def logout():
    st.session_state.logged_in = False
    st.session_state.user_type = None
    st.session_state.user_data = None
    st.session_state.current_page = 'Dashboard'
    st.rerun()

# Main app logic
if not st.session_state.logged_in:
    
    # Login/Signup page
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("<h1 style='text-align: center; color: white;'>🎓 Smart Campus Recruitment</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: white;'>AI-Powered Talent Acquisition Platform</p>", unsafe_allow_html=True)
        
        # Login/Signup tabs
        tab1, tab2 = st.tabs(["🔐 Login", "✨ Sign Up"])
        
        with tab1:
            st.markdown("<div class='login-container'>", unsafe_allow_html=True)
            
            st.markdown("<div style='text-align: center; color: #667eea; font-size: 2rem; font-weight: bold; margin-bottom: 0.5rem;'>Welcome Back!</div>", unsafe_allow_html=True)
            st.markdown("<div style='text-align: center; color: #666; margin-bottom: 2rem;'>Select your role and login</div>", unsafe_allow_html=True)
            
            # User type selection
            user_type = st.selectbox(
                "I am a:",
                ["Student", "Recruiter", "Institute"],
                key="login_user_type"
            )
            
            st.markdown("---")
            
            # Login form
            email = st.text_input("📧 Email", placeholder="Enter your email")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
            
            if st.button("Login", key="login_btn"):
                if email and password:
                    user_data, user_role = verify_login(email, password, user_type)
                    if user_data:
                        st.session_state.logged_in = True
                        st.session_state.user_type = user_role
                        st.session_state.user_data = user_data
                        st.success(f"✅ Welcome back!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid credentials. Please try again.")
                else:
                    st.warning("⚠️ Please fill in all fields")
            
            st.markdown("</div>", unsafe_allow_html=True)
        
        with tab2:
            st.markdown("<div class='login-container'>", unsafe_allow_html=True)
            
            st.markdown("<div style='text-align: center; color: #667eea; font-size: 2rem; font-weight: bold; margin-bottom: 0.5rem;'>Create Account</div>", unsafe_allow_html=True)
            st.markdown("<div style='text-align: center; color: #666; margin-bottom: 2rem;'>Join our platform today!</div>", unsafe_allow_html=True)
            
            # Signup user type
            signup_type = st.selectbox(
                "I am a:",
                ["Student", "Recruiter"],
                key="signup_user_type"
            )
            
            st.markdown("---")
            
            if signup_type == "Student":
                # Student signup form
                col_a, col_b = st.columns(2)
                with col_a:
                    signup_name = st.text_input("Full Name", placeholder="John Doe")
                    signup_email = st.text_input("Email", placeholder="student@example.com", key="student_email")
                    signup_college = st.text_input("College Name", placeholder="CCOEW Pune")
                    signup_cgpa = st.number_input("CGPA", min_value=0.0, max_value=10.0, step=0.01)
                
                with col_b:
                    signup_degree = st.selectbox("Degree", ["B.Tech", "M.Tech", "BCA", "MCA", "B.Sc", "M.Sc"])
                    signup_branch = st.text_input("Branch", placeholder="Computer Engineering")
                    signup_grad_year = st.number_input("Graduation Year", min_value=2024, max_value=2030, step=1)
                    signup_password = st.text_input("Password", type="password", placeholder="Create password", key="student_pass")
                
                if st.button("Create Student Account", key="signup_student_btn"):
                    if all([signup_name, signup_email, signup_college, signup_degree, signup_branch, signup_grad_year, signup_password]):
                        try:
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            password_hash = hash_password(signup_password)
                            
                            cursor.execute('''
                                INSERT INTO students (email, password_hash, full_name, college_name, 
                                                    degree, branch, cgpa, graduation_year)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (signup_email, password_hash, signup_name, signup_college, 
                                  signup_degree, signup_branch, signup_cgpa, signup_grad_year))
                            
                            conn.commit()
                            conn.close()
                            st.success("✅ Account created successfully! Please login.")
                        except sqlite3.IntegrityError:
                            st.error("❌ Email already exists. Please use a different email.")
                        except Exception as e:
                            st.error(f"❌ Error: {str(e)}")
                    else:
                        st.warning("⚠️ Please fill in all fields")
            
            elif signup_type == "Recruiter":
                # Recruiter signup form
                col_a, col_b = st.columns(2)
                with col_a:
                    rec_name = st.text_input("Your Name", placeholder="Jane Smith")
                    rec_email = st.text_input("Email", placeholder="recruiter@company.com", key="rec_email")
                    rec_company = st.text_input("Company Name", placeholder="Tech Corp Inc.")
                    rec_designation = st.text_input("Designation", placeholder="HR Manager")
                
                with col_b:
                    rec_phone = st.text_input("Phone", placeholder="+91 1234567890")
                    rec_website = st.text_input("Company Website", placeholder="https://company.com")
                    rec_industry = st.selectbox("Industry", ["IT/Software", "Finance", "Manufacturing", "Healthcare", "Other"])
                    rec_password = st.text_input("Password", type="password", placeholder="Create password", key="rec_pass")
                
                if st.button("Create Recruiter Account", key="signup_rec_btn"):
                    if all([rec_name, rec_email, rec_company, rec_designation, rec_password]):
                        try:
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            password_hash = hash_password(rec_password)
                            
                            cursor.execute('''
                                INSERT INTO recruiters (email, password_hash, company_name, 
                                                      recruiter_name, designation, phone, 
                                                      company_website, industry)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (rec_email, password_hash, rec_company, rec_name, 
                                  rec_designation, rec_phone, rec_website, rec_industry))
                            
                            conn.commit()
                            conn.close()
                            st.success("✅ Account created successfully! Please login.")
                        except sqlite3.IntegrityError:
                            st.error("❌ Email already exists. Please use a different email.")
                        except Exception as e:
                            st.error(f"❌ Error: {str(e)}")
                    else:
                        st.warning("⚠️ Please fill in all required fields")
            
            st.markdown("</div>", unsafe_allow_html=True)

else:
    # STUDENT DASHBOARD
    if st.session_state.user_type == "student":
        student_id = st.session_state.user_data['student_id']
        
        # Sidebar navigation
        st.sidebar.title("🎓 Student Portal")
        st.sidebar.markdown("---")
        
        # Profile photo placeholder
        st.sidebar.markdown(f"""
            <div style='text-align: center; margin-bottom: 1rem;'>
                <div style='width: 100px; height: 100px; border-radius: 50%; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            margin: 0 auto; display: flex; align-items: center; justify-content: center; font-size: 3rem; color: white;'>
                    {st.session_state.user_data['full_name'][0].upper()}
                </div>
                <h3 style='margin-top: 1rem;'>{st.session_state.user_data['full_name']}</h3>
                <p style='color: #666;'>{st.session_state.user_data['branch']}</p>
                <p style='color: #666;'>CGPA: {st.session_state.user_data['cgpa']}</p>
            </div>
        """, unsafe_allow_html=True)
        
        st.sidebar.markdown("---")
        
        # Navigation
        page = st.sidebar.radio(
            "Navigation",
            ["🏠 Dashboard", "👤 Profile", "💼 My Applications", "🔍 Job Search"],
            key="nav_radio"
        )
        
        st.sidebar.markdown("---")
        if st.sidebar.button("🚪 Logout"):
            logout()
        
        # PAGE: DASHBOARD
        if page == "🏠 Dashboard":
            st.title("🏠 Dashboard")
            
            # Quick stats
            applications = get_student_applications(student_id)
            skills = get_student_skills(student_id)
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown("""<div class='metric-card'>
                    <h2 style='color: #667eea; margin: 0;'>{}</h2>
                    <p style='color: #666; margin: 0;'>Applications</p>
                </div>""".format(len(applications)), unsafe_allow_html=True)
            
            with col2:
                shortlisted = len([a for a in applications if a['application_status'] == 'Shortlisted'])
                st.markdown("""<div class='metric-card'>
                    <h2 style='color: #27ae60; margin: 0;'>{}</h2>
                    <p style='color: #666; margin: 0;'>Shortlisted</p>
                </div>""".format(shortlisted), unsafe_allow_html=True)
            
            with col3:
                st.markdown("""<div class='metric-card'>
                    <h2 style='color: #3498db; margin: 0;'>{}</h2>
                    <p style='color: #666; margin: 0;'>Skills Added</p>
                </div>""".format(len(skills)), unsafe_allow_html=True)
            
            with col4:
                profile_completion = min(100, 40 + len(skills) * 10 + (20 if applications else 0))
                st.markdown("""<div class='metric-card'>
                    <h2 style='color: #f39c12; margin: 0;'>{}%</h2>
                    <p style='color: #666; margin: 0;'>Profile Complete</p>
                </div>""".format(profile_completion), unsafe_allow_html=True)
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Recommended Jobs Section
            st.markdown("### 🎯 Recommended Jobs For You")
            st.markdown("*Based on your skills and profile*")
            
            recommended_jobs = get_recommended_jobs(student_id)
            
            if not recommended_jobs:
                st.info("💡 Add skills to your profile to get personalized job recommendations!")
            else:
                for job in recommended_jobs[:5]:  # Show top 5
                    with st.container():
                        st.markdown(f"""
                        <div class='job-card'>
                            <div style='display: flex; justify-content: space-between; align-items: start;'>
                                <div style='flex: 1;'>
                                    <h3 style='color: #2c3e50; margin: 0 0 0.5rem 0;'>{job['job_title']}</h3>
                                    <p style='color: #667eea; font-weight: bold; margin: 0 0 0.5rem 0;'>🏢 {job['company_name']}</p>
                                    <p style='color: #666; margin: 0;'>📍 {job['location']} | 💼 {job['job_type']}</p>
                                    <p style='color: #666; margin: 0.5rem 0;'>💰 {job.get('salary_range', 'Not specified')}</p>
                                    {f"<p style='color: #27ae60; margin: 0;'>✨ {job['matching_skills']} matching skills</p>" if job.get('matching_skills', 0) > 0 else ""}
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        col_a, col_b, col_c = st.columns([2, 1, 1])
                        with col_b:
                            if st.button("View Details", key=f"view_{job['job_id']}"):
                                st.info("Job details page coming soon!")
                        with col_c:
                            if st.button("Apply Now", key=f"apply_{job['job_id']}", type="primary"):
                                # Check if already applied
                                already_applied = any(a['job_id'] == job['job_id'] for a in applications)
                                if already_applied:
                                    st.warning("⚠️ You've already applied to this job!")
                                else:
                                    # Create application
                                    conn = get_db_connection()
                                    cursor = conn.cursor()
                                    cursor.execute('''
                                        INSERT INTO applications (student_id, job_id, application_status)
                                        VALUES (?, ?, 'Submitted')
                                    ''', (student_id, job['job_id']))
                                    conn.commit()
                                    conn.close()
                                    st.success("✅ Application submitted successfully!")
                                    st.rerun()
        
        # PAGE: PROFILE
        elif page == "👤 Profile":
            st.title("👤 My Profile")
            
            tab1, tab2, tab3, tab4 = st.tabs([
                "📚 Academic Records", 
                "💡 Skills", 
                "📁 Projects & Experience",
                "🎯 Career Preferences"
            ])
            
            with tab1:
                st.subheader("Academic Information")
                col1, col2 = st.columns(2)
                
                with col1:
                    st.text_input("Full Name", value=st.session_state.user_data['full_name'], disabled=True)
                    st.text_input("Email", value=st.session_state.user_data['email'], disabled=True)
                    st.text_input("College", value=st.session_state.user_data['college_name'], disabled=True)
                
                with col2:
                    st.text_input("Degree", value=st.session_state.user_data['degree'], disabled=True)
                    st.text_input("Branch", value=st.session_state.user_data['branch'], disabled=True)
                    st.number_input("CGPA", value=float(st.session_state.user_data['cgpa']), disabled=True)
                
                st.text_input("Graduation Year", value=str(st.session_state.user_data['graduation_year']), disabled=True)
            
            with tab2:
                st.subheader("Skills")
                
                # Display existing skills
                skills = get_student_skills(student_id)
                if skills:
                    st.markdown("**Your Skills:**")
                    
                    # Group skills by category if available
                    skill_categories = {}
                    for s in skills:
                        category = s.get('category', 'General')
                        if category not in skill_categories:
                            skill_categories[category] = []
                        skill_categories[category].append(s)
                    
                    for category, category_skills in skill_categories.items():
                        if category and category != 'None':
                            st.markdown(f"**{category}:**")
                        skills_html = "".join([
                            f"<span class='skill-badge'>{s['skill_name']} - {s['proficiency_level']}</span>"
                            for s in category_skills
                        ])
                        st.markdown(skills_html, unsafe_allow_html=True)
                        st.markdown("<br>", unsafe_allow_html=True)
                else:
                    st.info("No skills added yet. Upload your resume to auto-extract skills or add manually below!")
                
                st.markdown("---")
                
                # Add new skill manually
                st.markdown("**Add Skill Manually:**")
                col1, col2, col3 = st.columns([2, 1, 1])
                
                with col1:
                    new_skill = st.text_input("Skill Name", placeholder="e.g., Python, Leadership, Financial Analysis")
                with col2:
                    proficiency = st.selectbox("Proficiency", ["Beginner", "Intermediate", "Advanced", "Expert"])
                with col3:
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button("Add Skill"):
                        if new_skill:
                            if add_student_skill(student_id, new_skill, proficiency):
                                st.success(f"✅ Added {new_skill}!")
                                st.rerun()
                            else:
                                st.warning("⚠️ Skill already exists in your profile!")
                        else:
                            st.warning("⚠️ Please enter a skill name")
            
            with tab3:
                st.subheader("Projects & Experience")
                
                # Resume Upload Section with Auto-Extract
                st.markdown("### 📄 Upload Resume (Auto-Extract Information)")
                st.info("💡 Upload your resume and we'll automatically extract skills, experience, and links!")
                
                current_resume = st.session_state.user_data.get('resume_path')
                if current_resume:
                    st.success(f"✅ Resume uploaded")
                    col_a, col_b = st.columns([3, 1])
                    with col_b:
                        if st.button("🗑️ Remove Resume"):
                            update_student_profile(student_id, resume_path=None)
                            st.session_state.user_data['resume_path'] = None
                            st.rerun()
                
                # Only show uploader if no resume exists
                if not current_resume:
                    uploaded_file = st.file_uploader("Choose your resume (PDF)", type=['pdf'], key="resume_upload")
                    
                    if uploaded_file and 'resume_processed' not in st.session_state:
                        # Mark as being processed to prevent re-processing
                        st.session_state.resume_processed = True
                        
                        # Save file first
                        import os
                        resume_folder = "resumes"
                        if not os.path.exists(resume_folder):
                            os.makedirs(resume_folder)
                        
                        file_path = os.path.join(resume_folder, f"student_{student_id}_{uploaded_file.name}")
                        
                        with open(file_path, "wb") as f:
                            f.write(uploaded_file.getbuffer())
                        
                        # Update database with file path
                        update_student_profile(student_id, resume_path=file_path)
                        st.session_state.user_data['resume_path'] = file_path
                        
                        # Parse resume silently
                        try:
                            from resume_parser import ResumeParser, store_extracted_data
                            
                            parser = ResumeParser()
                            file_content = uploaded_file.getvalue()
                            parsed_data = parser.parse_resume(file_content)
                            
                            if parsed_data['success']:
                                # Store extracted data
                                store_extracted_data(student_id, parsed_data)
                                
                                # Update session state
                                if parsed_data.get('linkedin_url'):
                                    st.session_state.user_data['linkedin_url'] = parsed_data['linkedin_url']
                                if parsed_data.get('github_url'):
                                    st.session_state.user_data['github_url'] = parsed_data['github_url']
                                
                                st.success(f"✅ Resume uploaded successfully! Extracted {len(parsed_data.get('skills', []))} skills and {len(parsed_data.get('experience', []))} experiences.")
                            else:
                                st.success("✅ Resume uploaded successfully!")
                        
                        except ImportError:
                            st.success("✅ Resume uploaded successfully!")
                            st.warning("⚠️ Resume parser not available. Install PyPDF2: pip install PyPDF2")
                        except Exception as e:
                            st.success("✅ Resume uploaded successfully!")
                            st.info("💡 You can add information manually in the Skills tab.")
                        
                        # Clear the processed flag after a delay
                        if 'resume_processed' in st.session_state:
                            del st.session_state.resume_processed
                
                st.markdown("---")
                
                # Display extracted/stored experience
                st.markdown("### 💼 Work Experience")
                
                # Get work experience from database
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM work_experience 
                    WHERE student_id = ?
                    ORDER BY is_current DESC, start_date DESC
                ''', (student_id,))
                experiences = [dict(row) for row in cursor.fetchall()]
                conn.close()
                
                if experiences:
                    for exp in experiences:
                        with st.expander(f"💼 {exp['job_title']} {' (Current)' if exp.get('is_current') else ''}", expanded=False):
                            if exp.get('company_name'):
                                st.markdown(f"**Company:** {exp['company_name']}")
                            if exp.get('location'):
                                st.markdown(f"**Location:** {exp['location']}")
                            if exp.get('start_date') or exp.get('end_date'):
                                date_str = f"{exp.get('start_date', 'N/A')} - {exp.get('end_date', 'Present') if not exp.get('is_current') else 'Present'}"
                                st.markdown(f"**Duration:** {date_str}")
                            if exp.get('description'):
                                st.markdown(f"**Description:** {exp['description']}")
                else:
                    st.info("📋 No work experience added yet. Upload your resume to auto-extract or add manually.")
                
                # Add experience manually
                st.markdown("**Add Work Experience Manually:**")
                with st.form("add_experience_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        exp_title = st.text_input("Job Title*", placeholder="e.g., Software Engineer Intern")
                        exp_company = st.text_input("Company Name*", placeholder="e.g., Tech Corp")
                        exp_location = st.text_input("Location", placeholder="e.g., Mumbai, India")
                    
                    with col2:
                        exp_start = st.date_input("Start Date")
                        exp_is_current = st.checkbox("Currently Working Here")
                        exp_end = st.date_input("End Date") if not exp_is_current else None
                    
                    exp_description = st.text_area("Description", placeholder="Describe your responsibilities and achievements...")
                    
                    submitted = st.form_submit_button("➕ Add Experience")
                    
                    if submitted:
                        if exp_title and exp_company:
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            cursor.execute('''
                                INSERT INTO work_experience (student_id, job_title, company_name, 
                                                            location, start_date, end_date, 
                                                            is_current, description)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (student_id, exp_title, exp_company, exp_location,
                                  str(exp_start), str(exp_end) if exp_end else None, 
                                  exp_is_current, exp_description))
                            conn.commit()
                            conn.close()
                            st.success("✅ Work experience added!")
                            st.rerun()
                        else:
                            st.error("⚠️ Please fill in Job Title and Company Name")
                
                st.markdown("---")
                
                # Profile Links
                st.markdown("### 🔗 Profile Links")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    github_url = st.text_input("GitHub URL", 
                                              value=st.session_state.user_data.get('github_url', '') or '',
                                              placeholder="https://github.com/yourusername")
                    
                    portfolio_url = st.text_input("Portfolio URL", 
                                                 value='',
                                                 placeholder="https://yourportfolio.com")
                
                with col2:
                    linkedin_url = st.text_input("LinkedIn URL", 
                                                value=st.session_state.user_data.get('linkedin_url', '') or '',
                                                placeholder="https://linkedin.com/in/yourprofile")
                
                if st.button("💾 Save Links"):
                    update_student_profile(student_id, 
                                         github_url=github_url, 
                                         linkedin_url=linkedin_url)
                    st.session_state.user_data['github_url'] = github_url
                    st.session_state.user_data['linkedin_url'] = linkedin_url
                    st.success("✅ Profile links saved!")
                    st.rerun()
            
            with tab4:
                st.subheader("Career Preferences")
                
                # Get current preferences from database
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM students WHERE student_id = ?', (student_id,))
                student = dict(cursor.fetchone())
                conn.close()
                
                # Preferred Job Roles
                st.markdown("### 🎯 Preferred Job Roles")
                
                # Common job roles by category
                job_roles_options = {
                    "Engineering": ["Software Engineer", "Data Scientist", "Web Developer", "Mobile Developer", 
                                   "DevOps Engineer", "ML Engineer", "Full Stack Developer", "Backend Developer", 
                                   "Frontend Developer", "Cloud Engineer", "Cybersecurity Analyst"],
                    "Business": ["Business Analyst", "Product Manager", "Project Manager", "Consultant", 
                                "Marketing Manager", "Sales Executive", "Operations Manager"],
                    "Finance": ["Financial Analyst", "Investment Banker", "Accountant", "Risk Analyst", 
                               "Equity Research Analyst", "Portfolio Manager"],
                    "Medical": ["Medical Officer", "Clinical Research Associate", "Healthcare Consultant", 
                               "Pharmaceutical Research", "Medical Coding Specialist"],
                    "Design": ["UI/UX Designer", "Graphic Designer", "Product Designer", "Design Strategist"],
                    "Other": ["Content Writer", "HR Manager", "Data Analyst", "Research Scientist"]
                }
                
                all_roles = []
                for category, roles in job_roles_options.items():
                    all_roles.extend(roles)
                
                preferred_roles = st.multiselect(
                    "Select your preferred job roles (up to 5)",
                    options=sorted(all_roles),
                    max_selections=5,
                    help="Choose the roles you're most interested in"
                )
                
                st.markdown("---")
                
                # Preferred Locations
                st.markdown("### 📍 Preferred Locations")
                
                india_cities = ["Mumbai", "Pune", "Bangalore", "Hyderabad", "Delhi/NCR", "Chennai", 
                               "Kolkata", "Ahmedabad", "Chandigarh", "Jaipur", "Kochi", "Indore"]
                
                international = ["Remote", "USA", "UK", "Canada", "Germany", "Singapore", "Dubai", "Australia"]
                
                all_locations = india_cities + international
                
                preferred_locations = st.multiselect(
                    "Select your preferred work locations (up to 5)",
                    options=all_locations,
                    max_selections=5,
                    help="Choose where you'd like to work"
                )
                
                st.markdown("---")
                
                # Job Type Preferences
                st.markdown("### 💼 Job Type Preferences")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    job_types = st.multiselect(
                        "Job Type",
                        ["Full-time", "Internship", "Part-time", "Contract", "Freelance"],
                        help="Select all that apply"
                    )
                    
                    work_mode = st.multiselect(
                        "Work Mode",
                        ["On-site", "Remote", "Hybrid"],
                        help="Select your preferred work mode"
                    )
                
                with col2:
                    expected_salary = st.text_input(
                        "Expected Salary Range (LPA)",
                        placeholder="e.g., 5-8 LPA or 15-20 LPA",
                        help="Enter your expected salary range"
                    )
                    
                    notice_period = st.selectbox(
                        "Notice Period / Availability",
                        ["Immediate", "15 days", "1 month", "2 months", "3 months", "After graduation"],
                        help="When can you join?"
                    )
                
                st.markdown("---")
                
                # Industry Preferences
                st.markdown("### 🏭 Industry Preferences")
                
                industries = ["IT/Software", "Finance/Banking", "Healthcare", "E-commerce", "Manufacturing", 
                             "Consulting", "Education", "Retail", "Telecommunications", "Automotive", 
                             "Pharmaceuticals", "Media/Entertainment", "Real Estate", "Logistics", "Other"]
                
                preferred_industries = st.multiselect(
                    "Preferred Industries (up to 5)",
                    options=industries,
                    max_selections=5,
                    help="Select industries you're interested in"
                )
                
                st.markdown("---")
                
                # Additional Preferences
                st.markdown("### ⚙️ Additional Preferences")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    willing_to_relocate = st.checkbox("Willing to Relocate", value=True)
                    open_to_travel = st.checkbox("Open to Travel (Business Trips)", value=True)
                
                with col2:
                    considering_higher_studies = st.checkbox("Considering Higher Studies", value=False)
                    open_to_startup = st.checkbox("Open to Startup Opportunities", value=True)
                
                # Special requirements
                special_requirements = st.text_area(
                    "Special Requirements / Notes (Optional)",
                    placeholder="Any specific requirements or preferences...",
                    help="e.g., Need visa sponsorship, prefer women-only teams, etc."
                )
                
                st.markdown("---")
                
                # Save button
                if st.button("💾 Save Preferences", type="primary", use_container_width=True):
                    # Convert lists to JSON strings for storage
                    import json
                    
                    preferences_data = {
                        'preferred_roles': json.dumps(preferred_roles),
                        'preferred_locations': json.dumps(preferred_locations),
                        'job_types': json.dumps(job_types),
                        'work_mode': json.dumps(work_mode),
                        'expected_salary': expected_salary,
                        'notice_period': notice_period,
                        'preferred_industries': json.dumps(preferred_industries),
                        'willing_to_relocate': willing_to_relocate,
                        'open_to_travel': open_to_travel,
                        'considering_higher_studies': considering_higher_studies,
                        'open_to_startup': open_to_startup,
                        'special_requirements': special_requirements
                    }
                    
                    # For now, we'll store as JSON in a text field
                    # In production, create a separate career_preferences table
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    
                    # Add column if it doesn't exist (for compatibility)
                    try:
                        cursor.execute('''
                            ALTER TABLE students ADD COLUMN career_preferences TEXT
                        ''')
                    except:
                        pass  # Column already exists
                    
                    cursor.execute('''
                        UPDATE students 
                        SET career_preferences = ?
                        WHERE student_id = ?
                    ''', (json.dumps(preferences_data), student_id))
                    
                    conn.commit()
                    conn.close()
                    
                    st.success("✅ Career preferences saved successfully!")
                    st.info("💡 Your preferences will help us recommend the best job matches for you!")
                
                # Load existing preferences if available
                if student.get('career_preferences'):
                    try:
                        import json
                        saved_prefs = json.loads(student['career_preferences'])
                        
                        with st.expander("📋 View Saved Preferences", expanded=False):
                            st.json(saved_prefs)
                    except:
                        pass
        
        # PAGE: MY APPLICATIONS
        elif page == "💼 My Applications":
            st.title("💼 My Applications")
            
            applications = get_student_applications(student_id)
            
            if not applications:
                st.info("📭 You haven't applied to any jobs yet. Check out the Dashboard for recommendations!")
            else:
                # Filter options
                col1, col2 = st.columns([3, 1])
                with col1:
                    search_filter = st.text_input("🔍 Search by company or job title", "")
                with col2:
                    status_filter = st.selectbox("Filter by Status", 
                                                ["All", "Submitted", "Under Review", "Shortlisted", "Interview", "Rejected"])
                
                # Display applications
                filtered_apps = applications
                if search_filter:
                    filtered_apps = [a for a in filtered_apps if 
                                   search_filter.lower() in a['job_title'].lower() or 
                                   search_filter.lower() in a['company_name'].lower()]
                if status_filter != "All":
                    filtered_apps = [a for a in filtered_apps if a['application_status'] == status_filter]
                
                st.markdown(f"**Showing {len(filtered_apps)} of {len(applications)} applications**")
                st.markdown("---")
                
                for app in filtered_apps:
                    status_class = {
                        'Submitted': 'status-pending',
                        'Under Review': 'status-pending',
                        'Shortlisted': 'status-shortlisted',
                        'Interview': 'status-interview',
                        'Rejected': 'status-rejected'
                    }.get(app['application_status'], 'status-pending')
                    
                    with st.container():
                        st.markdown(f"""
                        <div class='job-card'>
                            <div style='display: flex; justify-content: space-between; align-items: start;'>
                                <div style='flex: 1;'>
                                    <h3 style='color: #2c3e50; margin: 0 0 0.5rem 0;'>{app['job_title']}</h3>
                                    <p style='color: #667eea; font-weight: bold; margin: 0 0 0.5rem 0;'>🏢 {app['company_name']}</p>
                                    <p style='color: #666; margin: 0;'>📍 {app['location']} | 💼 {app['job_type']}</p>
                                    <p style='color: #666; margin: 0.5rem 0;'>📅 Applied: {app['applied_at'][:10]}</p>
                                </div>
                                <div style='text-align: right;'>
                                    <p class='{status_class}' style='margin: 0; font-size: 1.1rem;'>{app['application_status']}</p>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Application progress
                        progress_stages = ['Submitted', 'Under Review', 'Shortlisted', 'Interview', 'Offered']
                        current_stage_idx = 0
                        for i, stage in enumerate(progress_stages):
                            if app['application_status'] == stage:
                                current_stage_idx = i
                                break
                        
                        cols = st.columns(5)
                        for i, stage in enumerate(progress_stages):
                            with cols[i]:
                                if i <= current_stage_idx and app['application_status'] != 'Rejected':
                                    st.markdown(f"✅ **{stage}**")
                                else:
                                    st.markdown(f"⚪ {stage}")
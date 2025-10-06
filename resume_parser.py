"""
Resume Parser - Extract skills, experience, and links from resume
Uses PyPDF2 for PDF parsing and regex for information extraction
"""

import re
import PyPDF2
from io import BytesIO

class ResumeParser:
    """
    Extracts key information from resume PDFs
    """
    
    def __init__(self):
        # Comprehensive skill keywords database
        self.skill_keywords = {
            # Technical Skills
            'programming': ['python', 'java', 'javascript', 'c++', 'c#', 'ruby', 'php', 'swift', 'kotlin', 'go', 'rust', 'typescript', 'r', 'matlab', 'scala'],
            'web': ['html', 'css', 'react', 'angular', 'vue', 'node.js', 'express', 'django', 'flask', 'spring boot', 'asp.net', 'next.js', 'nuxt'],
            'mobile': ['android', 'ios', 'react native', 'flutter', 'xamarin', 'ionic'],
            'database': ['sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'cassandra', 'oracle', 'sqlite', 'firebase'],
            'cloud': ['aws', 'azure', 'google cloud', 'gcp', 'docker', 'kubernetes', 'jenkins', 'terraform', 'ansible'],
            'data_science': ['machine learning', 'deep learning', 'data analysis', 'pandas', 'numpy', 'tensorflow', 'pytorch', 'scikit-learn', 'keras', 'nlp', 'computer vision', 'data visualization', 'tableau', 'power bi'],
            'tools': ['git', 'github', 'gitlab', 'jira', 'confluence', 'postman', 'swagger', 'vs code', 'intellij', 'eclipse'],
            
            # Business & Management Skills
            'business': ['business analysis', 'market research', 'financial analysis', 'project management', 'product management', 'strategic planning', 'business development'],
            'management': ['team leadership', 'agile', 'scrum', 'kanban', 'stakeholder management', 'risk management', 'change management'],
            'marketing': ['digital marketing', 'seo', 'sem', 'social media marketing', 'content marketing', 'email marketing', 'marketing analytics', 'brand management'],
            'finance': ['financial modeling', 'accounting', 'budgeting', 'forecasting', 'valuation', 'investment analysis', 'excel', 'quickbooks', 'sap'],
            
            # Medical & Healthcare Skills
            'medical': ['patient care', 'clinical research', 'diagnosis', 'surgery', 'emergency medicine', 'radiology', 'pathology', 'pharmacology'],
            'healthcare': ['electronic health records', 'ehr', 'medical coding', 'hipaa', 'healthcare management', 'telemedicine'],
            
            # Soft Skills
            'soft_skills': ['communication', 'leadership', 'teamwork', 'problem solving', 'critical thinking', 'time management', 'adaptability', 'creativity', 'presentation', 'negotiation', 'public speaking'],
            
            # Design
            'design': ['ui/ux', 'figma', 'adobe photoshop', 'adobe illustrator', 'sketch', 'invision', 'wireframing', 'prototyping', 'graphic design'],
        }
        
        # Flatten all skills into a single list for easy matching
        self.all_skills = []
        for category, skills in self.skill_keywords.items():
            self.all_skills.extend(skills)
    
    def extract_text_from_pdf(self, file_content):
        """Extract text from PDF file"""
        try:
            pdf_file = BytesIO(file_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text.lower()
        except Exception as e:
            print(f"Error extracting PDF text: {e}")
            return ""
    
    def extract_emails(self, text):
        """Extract email addresses"""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        return list(set(emails))
    
    def extract_phone_numbers(self, text):
        """Extract phone numbers"""
        phone_pattern = r'[\+\(]?[1-9][0-9 .\-\(\)]{8,}[0-9]'
        phones = re.findall(phone_pattern, text)
        return list(set(phones))
    
    def extract_urls(self, text):
        """Extract URLs (LinkedIn, GitHub, Portfolio)"""
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, text)
        
        links = {
            'linkedin': None,
            'github': None,
            'portfolio': None,
            'other': []
        }
        
        for url in urls:
            if 'linkedin.com' in url:
                links['linkedin'] = url
            elif 'github.com' in url:
                links['github'] = url
            elif any(domain in url for domain in ['portfolio', 'personal', 'website', 'blog']):
                links['portfolio'] = url
            else:
                links['other'].append(url)
        
        return links
    
    def extract_skills(self, text):
        """Extract skills from resume text"""
        found_skills = []
        
        for skill in self.all_skills:
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text, re.IGNORECASE):
                found_skills.append(skill.title())
        
        found_skills = sorted(list(set(found_skills)))
        return found_skills
    
    def extract_experience(self, text):
        """Extract work experience from resume"""
        experiences = []
        lines = text.split('\n')
        
        in_experience_section = False
        current_experience = {}
        previous_line = ""
        
        for line in lines:
            original_line = line
            line = line.strip()
            if not line:
                continue
            
            line_lower = line.lower()
            
            # Check for experience section
            exp_headers = ['experience', 'work history', 'employment', 'professional experience', 'work experience']
            if any(header in line_lower for header in exp_headers) and len(line) < 80:
                in_experience_section = True
                print(f"DEBUG: Found experience section: {line}")
                continue
            
            # Check for stop headers
            stop_headers = ['education', 'skill', 'project', 'certification', 'achievement']
            if in_experience_section and any(header in line_lower for header in stop_headers) and len(line) < 80:
                print(f"DEBUG: Stopping at section: {line}")
                if current_experience and current_experience.get('title'):
                    experiences.append(current_experience)
                break
            
            if in_experience_section:
                print(f"DEBUG: Processing line: {original_line}")
                
                # Look for date patterns - using original line to preserve case
                date_patterns = [
                    r'\d{1,2}/\d{4}\s*[-–—to]\s*(\d{1,2}/\d{4}|present|current|Present|Current)',
                    r'\d{4}\s*[-–—to]\s*(present|current|Present|Current|\d{4})'
                ]
                
                date_match = None
                for pattern in date_patterns:
                    match = re.search(pattern, original_line, re.IGNORECASE)
                    if match:
                        date_match = match.group(0)
                        print(f"DEBUG: Found date: {date_match}")
                        break
                
                if date_match:
                    # Save previous experience
                    if current_experience and current_experience.get('title'):
                        experiences.append(current_experience)
                        print(f"DEBUG: Saved previous experience: {current_experience['title']}")
                    
                    # Extract title by removing date
                    title = original_line.replace(date_match, '').strip()
                    # Remove emoji and special chars
                    title = re.sub(r'[📅📍🏢💼•\-–—]', '', title).strip()
                    
                    # If title is empty, use previous line
                    if not title and previous_line:
                        title = previous_line
                        print(f"DEBUG: Using previous line as title: {title}")
                    
                    current_experience = {
                        'title': title if title else 'Position',
                        'duration': date_match,
                        'company': '',
                        'description': ''
                    }
                    print(f"DEBUG: Created new experience - Title: {title}, Duration: {date_match}")
                
                elif current_experience and current_experience.get('title'):
                    # This might be company name or description
                    if len(line) < 100 and not current_experience.get('company'):
                        # Check if it's not a description line
                        if not line.startswith(('•', '-', 'developed', 'led', 'managed', 'created', 'built')):
                            current_experience['company'] = original_line
                            print(f"DEBUG: Set company: {original_line}")
                    elif len(line) > 20:
                        # This is a description line
                        desc = original_line
                        if desc.startswith(('•', '-', '●')):
                            desc = desc[1:].strip()
                        current_experience['description'] += desc + ' '
            
            previous_line = original_line
        
        # Don't forget last experience
        if current_experience and current_experience.get('title'):
            experiences.append(current_experience)
            print(f"DEBUG: Saved last experience: {current_experience['title']}")
        
        print(f"DEBUG: Total raw experiences: {len(experiences)}")
        
        # Clean experiences
        cleaned = []
        for exp in experiences:
            if exp.get('title') and len(exp['title']) > 3:
                title = re.sub(r'\d{1,2}/\d{4}', '', exp['title'])
                title = re.sub(r'\s+', ' ', title).strip()
                exp['title'] = title
                
                if exp.get('description'):
                    exp['description'] = exp['description'][:1000].strip()
                
                if title.lower() not in ['position', 'role', 'job']:
                    cleaned.append(exp)
                    print(f"DEBUG: Cleaned experience - Title: {title}, Company: {exp.get('company', 'N/A')}")
        
        print(f"DEBUG: Total cleaned experiences: {len(cleaned)}")
        return cleaned
    
    def extract_education(self, text):
        """Extract education information"""
        education = []
        degree_patterns = [
            r'b\.?tech|bachelor of technology',
            r'b\.?e\.?|bachelor of engineering',
            r'm\.?tech|master of technology',
            r'mba|master of business administration',
            r'bba|bachelor of business administration',
            r'mbbs|bachelor of medicine',
            r'bca|bachelor of computer applications',
            r'mca|master of computer applications',
            r'b\.?sc|bachelor of science',
            r'm\.?sc|master of science'
        ]
        
        lines = text.split('\n')
        for line in lines:
            for pattern in degree_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    education.append(line.strip())
                    break
        
        return list(set(education))
    
    def parse_resume(self, file_content):
        """Main parsing function"""
        text = self.extract_text_from_pdf(file_content)
        
        if not text:
            return {
                'success': False,
                'message': 'Could not extract text from PDF'
            }
        
        skills = self.extract_skills(text)
        experience = self.extract_experience(text)
        education = self.extract_education(text)
        urls = self.extract_urls(text)
        emails = self.extract_emails(text)
        phones = self.extract_phone_numbers(text)
        
        return {
            'success': True,
            'skills': skills,
            'experience': experience,
            'education': education,
            'linkedin_url': urls['linkedin'],
            'github_url': urls['github'],
            'portfolio_url': urls['portfolio'],
            'emails': emails,
            'phones': phones
        }


def store_extracted_data(student_id, parsed_data):
    """Store parsed resume data in database"""
    import sqlite3
    
    conn = sqlite3.connect('campus_recruitment.db')
    cursor = conn.cursor()
    
    # Update student profile with links
    if parsed_data.get('linkedin_url'):
        cursor.execute('UPDATE students SET linkedin_url = ? WHERE student_id = ?',
                      (parsed_data['linkedin_url'], student_id))
    
    if parsed_data.get('github_url'):
        cursor.execute('UPDATE students SET github_url = ? WHERE student_id = ?',
                      (parsed_data['github_url'], student_id))
    
    if parsed_data.get('phones') and len(parsed_data['phones']) > 0:
        cursor.execute('UPDATE students SET phone = ? WHERE student_id = ?',
                      (parsed_data['phones'][0], student_id))
    
    # Store skills
    for skill_name in parsed_data.get('skills', []):
        cursor.execute('SELECT skill_id FROM skills WHERE skill_name = ?', (skill_name,))
        result = cursor.fetchone()
        
        if result:
            skill_id = result[0]
        else:
            cursor.execute('INSERT INTO skills (skill_name, category) VALUES (?, ?)',
                         (skill_name, 'General'))
            skill_id = cursor.lastrowid
        
        try:
            cursor.execute('''
                INSERT INTO student_skills (student_id, skill_id, proficiency_level)
                VALUES (?, ?, ?)
            ''', (student_id, skill_id, 'Intermediate'))
        except sqlite3.IntegrityError:
            pass
    
    # Store work experience
    for exp in parsed_data.get('experience', []):
        duration = exp.get('duration', '')
        start_date = None
        end_date = None
        is_current = False
        
        if duration:
            if 'present' in duration.lower() or 'current' in duration.lower():
                is_current = True
            
            date_parts = re.split(r'\s*[-–—]\s*', duration)
            if len(date_parts) >= 2:
                start_date = date_parts[0].strip()
                if not is_current:
                    end_date = date_parts[1].strip()
        
        try:
            cursor.execute('''
                INSERT INTO work_experience (student_id, job_title, company_name, 
                                            start_date, end_date, is_current, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (student_id, 
                  exp.get('title', 'Position'), 
                  exp.get('company', ''),
                  start_date,
                  end_date,
                  is_current,
                  exp.get('description', '')))
        except Exception as e:
            print(f"Error storing experience: {e}")
    
    conn.commit()
    conn.close()
    return True
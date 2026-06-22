import re
import os
import pypdf

# Comprehensive dictionary of skills across IT, management, marketing, administration, etc.
COMMON_SKILLS = [
    # Programming Languages
    "Python", "JavaScript", "Java", "C++", "C#", "Ruby", "Go", "Rust", "PHP", "Swift", "Kotlin", "TypeScript", "Scala", "R", "MATLAB",
    # Web Technologies
    "HTML", "CSS", "React", "Angular", "Vue", "Node.js", "Express", "Django", "Flask", "FastAPI", "Spring Boot", "Laravel", "jQuery", "Bootstrap",
    # Databases & Cloud
    "SQL", "MySQL", "PostgreSQL", "MongoDB", "NoSQL", "SQLite", "Oracle", "Redis", "AWS", "Azure", "GCP", "Google Cloud", "Firebase",
    # DevOps & Tools
    "Docker", "Kubernetes", "Git", "GitHub", "Linux", "Unix", "CI/CD", "Jenkins", "Ansible", "Terraform",
    # Data Science & AI
    "Machine Learning", "Deep Learning", "NLP", "Natural Language Processing", "Computer Vision", "TensorFlow", "PyTorch", 
    "Scikit-learn", "Pandas", "NumPy", "Data Analysis", "Data Science", "Tableau", "PowerBI", "R-Studio", "Statistics",
    # Business & Management
    "Project Management", "Agile", "Scrum", "Product Management", "Business Analysis", "Leadership", "Teamwork", 
    "Strategic Planning", "Operations Management", "Salesforce", "CRM", "HR", "Recruiting", "Human Resources",
    # Marketing & Design
    "Digital Marketing", "SEO", "Search Engine Optimization", "Content Writing", "Copywriting", "Social Media", 
    "UI/UX", "User Interface", "User Experience", "Figma", "Adobe Photoshop", "Adobe Illustrator", "Graphic Design",
    # General / Admin
    "Excel", "Word", "PowerPoint", "Microsoft Office", "Customer Service", "Customer Support", "Data Entry", 
    "Communication", "Problem Solving", "Critical Thinking", "Time Management", "Negotiation", "Public Speaking"
]

def extract_text_from_pdf(pdf_path):
    """
    Extracts text content from a PDF file using pypdf.
    """
    text = ""
    try:
        reader = pypdf.PdfReader(pdf_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
    return text

def parse_resume(file_path):
    """
    Parses a resume file (PDF or TXT) and returns structured info:
    name, email, phone, skills_list, experience_years.
    """
    text = ""
    file_ext = os.path.splitext(file_path)[1].lower()
    
    if file_ext == '.pdf':
        text = extract_text_from_pdf(file_path)
    elif file_ext in ['.txt', '.rtf']:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading text file {file_path}: {e}")
            text = ""
    else:
        # Fallback to reading it as a text file if extension is unknown
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            text = ""

    # Clean text slightly for analysis but keep structure for line-by-line checks
    clean_lines = [line.strip() for line in text.split('\n') if line.strip()]
    full_text_lower = text.lower()

    # 1. Extract Email
    email = "Not Found"
    email_match = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    if email_match:
        email = email_match.group(0)

    # 2. Extract Phone
    phone = "Not Found"
    # Matches formats: +1-234-567-8901, (123) 456-7890, 1234567890, etc.
    phone_match = re.search(r'\+?\d[\d\-\s\(\)]{8,}\d', text)
    if phone_match:
        phone = phone_match.group(0).strip()

    # 3. Extract Name
    name = "Unknown Candidate"
    # Find name by examining the first few non-empty lines
    # Usually the first line contains the name, unless it's too long or matches contact details
    for line in clean_lines[:4]:
        # Exclude lines that contain emails, phone numbers, website links, or general headers
        if "@" in line or any(p in line for p in ["http", "www", "resume", "cv", "page", "portfolio"]):
            continue
        # Check if the line has 2 to 4 words and contains mostly alphabet characters
        words = line.split()
        if 2 <= len(words) <= 4 and all(re.match(r'^[a-zA-Z.-]+$', w) for w in words):
            name = line
            break
    
    # 4. Extract Skills
    skills_list = []
    for skill in COMMON_SKILLS:
        # Handle special cases in skill names like C++ or C# which have regex special characters
        escaped_skill = re.escape(skill)
        # Match skill word boundaries
        # For C++ or C#, standard word boundary \b doesn't work well at the end. Use custom boundaries.
        if skill.endswith('+') or skill.endswith('#'):
            pattern = r'(?:^|[\s,;./])(' + escaped_skill + r')(?:$|[\s,;./])'
        else:
            pattern = r'\b' + escaped_skill + r'\b'
            
        if re.search(pattern, text, re.IGNORECASE):
            skills_list.append(skill)

    # 5. Extract Years of Experience
    experience_years = 0
    
    # Look for patterns like "5 years of experience", "8+ years in...", etc.
    exp_patterns = [
        r'(\d+)\+?\s*years?\s+(?:of\s+)?experience',
        r'(\d+)\+?\s*years?\s+(?:of\s+)?exp\b',
        r'(\d+)\+?\s*years?\s+in\b',
        r'experience\s*:\s*(\d+)\+?\s*years?'
    ]
    
    found_years = []
    for pattern in exp_patterns:
        matches = re.findall(pattern, full_text_lower)
        for m in matches:
            try:
                found_years.append(int(m))
            except ValueError:
                pass
                
    # Also look for date spans (e.g. 2018 - 2022 or 2015 to Present) and calculate total years
    # Regex matches year ranges
    date_range_pattern = r'\b(19\d{2}|20\d{2})\s*[-–—to]+\s*(20\d{2}|present|current|now)\b'
    date_matches = re.findall(date_range_pattern, full_text_lower)
    
    calculated_exp = 0
    import datetime
    current_year = datetime.datetime.now().year
    
    for start, end in date_matches:
        try:
            start_yr = int(start)
            if end in ['present', 'current', 'now']:
                end_yr = current_year
            else:
                end_yr = int(end)
            
            diff = end_yr - start_yr
            if 0 < diff < 45: # Filter out unrealistic date span differences
                calculated_exp += diff
        except ValueError:
            pass
            
    if found_years:
        experience_years = max(found_years)
    elif calculated_exp > 0:
        experience_years = min(calculated_exp, 40) # Limit to a maximum realistic experience
        
    return {
        "name": name,
        "email": email,
        "phone": phone,
        "skills_list": skills_list,
        "experience_years": experience_years,
        "resume_text": text
    }

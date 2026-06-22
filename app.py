import os
import sqlite3
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
from models.resume_parser import parse_resume
from models.job_matcher import get_job_recommendations, get_job_recommendations

app = Flask(__name__)

# Config
UPLOAD_FOLDER = 'uploads'
DATABASE_FOLDER = 'database'
DATABASE_PATH = os.path.join(DATABASE_FOLDER, 'jobs.db')
ALLOWED_EXTENSIONS = {'pdf', 'txt', 'rtf'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Ensure folders exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATABASE_FOLDER, exist_ok=True)

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create jobs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            description TEXT NOT NULL,
            skills_required TEXT NOT NULL,
            experience_required INTEGER DEFAULT 0,
            location TEXT,
            salary TEXT
        )
    ''')
    
    # Create candidates table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            skills TEXT,
            experience_years INTEGER DEFAULT 0,
            resume_text TEXT
        )
    ''')
    conn.commit()
    
    # Seed default SDG-aligned jobs if empty
    cursor.execute('SELECT COUNT(*) FROM jobs')
    if cursor.fetchone()[0] == 0:
        seed_jobs = [
            (
                "Python Backend Developer", 
                "EcoTech Solutions", 
                "Build carbon tracking APIs and clean energy optimization systems. Work with an international team of sustainability engineers to develop energy-grid optimization software that helps reduce carbon footprints.", 
                "Python, Flask, SQL, PostgreSQL, Docker, AWS, Git", 
                2, 
                "Remote / Nairobi, Kenya", 
                "$24,000 - $36,000 / year"
            ),
            (
                "Frontend Engineer (React)", 
                "EduAccess Global", 
                "Develop interactive learning platforms that run efficiently on low-bandwidth networks to support rural education initiatives in developing nations.", 
                "JavaScript, React, HTML, CSS, Git, UI/UX, TypeScript", 
                1, 
                "New Delhi, India (Hybrid)", 
                "₹8,00,000 - ₹12,00,000 / year"
            ),
            (
                "Data Analyst", 
                "AgriGrow Data", 
                "Analyze weather and crop data to provide smart insights to smallholder farmers, increasing crop yields and supporting sustainable farming practices in vulnerable regions.", 
                "Python, Excel, Pandas, SQL, Tableau, Data Analysis, Statistics", 
                3, 
                "Remote / Lagos, Nigeria", 
                "$15,000 - $22,000 / year"
            ),
            (
                "Digital Marketing Specialist", 
                "SolarSun Initiative", 
                "Run digital marketing and community outreach campaigns to promote local micro-grid solar installations for rural communities without electricity grids.", 
                "Digital Marketing, SEO, Social Media, Content Writing, Communication", 
                2, 
                "Cape Town, South Africa", 
                "R300,000 - R450,000 / year"
            ),
            (
                "Product Designer (UI/UX)", 
                "HealthCare Outreach", 
                "Design clean, mobile-first telemedicine interfaces that connect remote communities with doctors and healthcare advice quickly and securely.", 
                "UI/UX, Figma, User Experience, User Interface, Communication, Adobe Photoshop", 
                2, 
                "Remote / Manila, Philippines", 
                "₱600,000 - ₱900,000 / year"
            ),
            (
                "Project Manager (Agile)", 
                "CleanWater Systems", 
                "Manage the engineering sprints and community rollout of low-cost water purification stations across sub-Saharan villages, ensuring clean water access.", 
                "Project Management, Agile, Scrum, Leadership, Teamwork, Communication", 
                4, 
                "Accra, Ghana (On-site)", 
                "$18,000 - $26,000 / year"
            )
        ]
        
        cursor.executemany('''
            INSERT INTO jobs (title, company, description, skills_required, experience_required, location, salary)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', seed_jobs)
        conn.commit()
        print("Database seeded with sample SDG-aligned jobs successfully!")
        
    conn.close()

# Initialize Database
init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    conn = get_db_connection()
    jobs = conn.execute('SELECT * FROM jobs ORDER BY id DESC').fetchall()
    conn.close()
    return jsonify([dict(job) for job in jobs])

@app.route('/api/jobs', methods=['POST'])
def add_job():
    data = request.json
    if not data or not data.get('title') or not data.get('company'):
        return jsonify({"error": "Missing required job fields (title, company)"}), 400
        
    title = data.get('title')
    company = data.get('company')
    description = data.get('description', '')
    skills_required = data.get('skills_required', '')
    experience_required = int(data.get('experience_required', 0))
    location = data.get('location', '')
    salary = data.get('salary', '')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO jobs (title, company, description, skills_required, experience_required, location, salary)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (title, company, description, skills_required, experience_required, location, salary))
    job_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return jsonify({
        "message": "Job added successfully!",
        "job_id": job_id
    }), 201

@app.route('/api/upload', methods=['POST'])
def upload_resume():
    if 'resume' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400
        
    file = request.files['resume']
    if file.filename == '':
        return jsonify({"error": "No file selected for uploading"}), 400
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # Parse resume
        parsed_data = parse_resume(file_path)
        
        # Save to database
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO candidates (name, email, phone, skills, experience_years, resume_text)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            parsed_data['name'],
            parsed_data['email'],
            parsed_data['phone'],
            ','.join(parsed_data['skills_list']),
            parsed_data['experience_years'],
            parsed_data['resume_text']
        ))
        candidate_id = cursor.lastrowid
        conn.commit()
        
        # Retrieve all jobs to perform matching
        jobs = conn.execute('SELECT * FROM jobs').fetchall()
        jobs_list = [dict(job) for job in jobs]
        conn.close()
        
        # Clean up temporary uploaded file if desired (optional, keep it for logging)
        # os.remove(file_path)
        
        # Get matching recommendations
        recommendations = get_job_recommendations(parsed_data, jobs_list)
        
        return jsonify({
            "message": "Resume uploaded and matched successfully!",
            "candidate": {
                "id": candidate_id,
                "name": parsed_data['name'],
                "email": parsed_data['email'],
                "phone": parsed_data['phone'],
                "skills_list": parsed_data['skills_list'],
                "experience_years": parsed_data['experience_years']
            },
            "recommendations": recommendations
        })
        
    return jsonify({"error": "Allowed file types are PDF, TXT, RTF"}), 400

@app.route('/api/match', methods=['POST'])
def match_profile():
    data = request.json
    if not data:
        return jsonify({"error": "No data provided"}), 400
        
    skills_list = data.get('skills_list', [])
    if isinstance(skills_list, str):
        skills_list = [s.strip() for s in skills_list.split(',') if s.strip()]
        
    candidate_profile = {
        "name": data.get('name', 'Unknown Candidate'),
        "email": data.get('email', ''),
        "phone": data.get('phone', ''),
        "skills_list": skills_list,
        "experience_years": int(data.get('experience_years', 0)),
        "resume_text": data.get('resume_text', '') or ' '.join(skills_list)
    }
    
    conn = get_db_connection()
    jobs = conn.execute('SELECT * FROM jobs').fetchall()
    jobs_list = [dict(job) for job in jobs]
    conn.close()
    
    recommendations = get_job_recommendations(candidate_profile, jobs_list)
    
    return jsonify({
        "candidate": candidate_profile,
        "recommendations": recommendations
    })

@app.route('/api/candidates', methods=['GET'])
def get_candidates():
    conn = get_db_connection()
    candidates = conn.execute('SELECT * FROM candidates ORDER BY id DESC').fetchall()
    conn.close()
    
    candidates_list = []
    for cand in candidates:
        cand_dict = dict(cand)
        # Split skills string back to list
        skills_str = cand_dict.get('skills', '')
        cand_dict['skills_list'] = [s.strip() for s in skills_str.split(',') if s.strip()]
        candidates_list.append(cand_dict)
        
    return jsonify(candidates_list)

@app.route('/api/jobs/<int:job_id>/matches', methods=['GET'])
def get_job_matches(job_id):
    conn = get_db_connection()
    # Fetch target job
    job = conn.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    if not job:
        conn.close()
        return jsonify({"error": "Job not found"}), 404
        
    job_dict = dict(job)
    
    # Fetch all candidates
    candidates = conn.execute('SELECT * FROM candidates').fetchall()
    candidates_list = []
    
    for cand in candidates:
        cand_dict = dict(cand)
        skills_str = cand_dict.get('skills', '')
        skills_list = [s.strip() for s in skills_str.split(',') if s.strip()]
        
        # Format candidate profile for recommendation engine
        candidate_profile = {
            "resume_text": cand_dict.get('resume_text', ''),
            "skills_list": skills_list,
            "experience_years": cand_dict.get('experience_years', 0)
        }
        
        # Calculate match specifically against this job
        match_results = get_job_recommendations(candidate_profile, [job_dict])
        if match_results:
            match_data = match_results[0]
            
            # Enrich candidate dict
            cand_dict['skills_list'] = skills_list
            cand_dict['match_percentage'] = match_data['match_percentage']
            cand_dict['matched_skills'] = match_data['matched_skills']
            cand_dict['missing_skills'] = match_data['missing_skills']
            cand_dict['career_alignment'] = match_data['career_alignment']
            
            candidates_list.append(cand_dict)
            
    conn.close()
    
    # Sort candidates by match percentage descending
    candidates_list.sort(key=lambda x: x.get('match_percentage', 0), reverse=True)
    
    return jsonify({
        "job": job_dict,
        "matches": candidates_list
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

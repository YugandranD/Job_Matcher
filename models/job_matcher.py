import math
import re

# Try importing sklearn, fall back to pure-Python TF-IDF if unavailable
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("Warning: scikit-learn not available. Using pure-Python fallback for TF-IDF matching.")

def tokenize_and_preprocess(text):
    """
    Cleans, lowercases, and tokenizes a string of text.
    """
    text = text.lower()
    # Replace non-alphanumeric with spaces, then split
    tokens = re.findall(r'\b[a-z0-9+#\.-]+\b', text)
    return tokens

def compute_pure_python_similarity(candidate_doc, job_doc):
    """
    Computes Cosine Similarity using a pure Python bag-of-words (TF-IDF equivalent) representation.
    """
    c_tokens = tokenize_and_preprocess(candidate_doc)
    j_tokens = tokenize_and_preprocess(job_doc)
    
    if not c_tokens or not j_tokens:
        return 0.0

    # Create vocabulary
    vocab = set(c_tokens + j_tokens)
    
    # Calculate frequencies (TF)
    c_tf = {}
    for t in c_tokens:
        c_tf[t] = c_tf.get(t, 0) + 1
        
    j_tf = {}
    for t in j_tokens:
        j_tf[t] = j_tf.get(t, 0) + 1
        
    # Calculate Dot Product
    dot_product = 0.0
    for term in vocab:
        dot_product += c_tf.get(term, 0) * j_tf.get(term, 0)
        
    # Calculate Magnitudes
    c_mag = math.sqrt(sum(val ** 2 for val in c_tf.values()))
    j_mag = math.sqrt(sum(val ** 2 for val in j_tf.values()))
    
    if c_mag == 0 or j_mag == 0:
        return 0.0
        
    return dot_product / (c_mag * j_mag)

def get_job_recommendations(candidate_profile, jobs):
    """
    Compares a candidate profile against a list of jobs.
    Returns the list of jobs enriched with match score, skills analysis, and career growth recommendations.
    
    candidate_profile: dict containing 'resume_text', 'skills_list', 'experience_years'
    jobs: list of dicts containing job details (title, company, description, skills_required, experience_required)
    """
    recommendations = []
    
    candidate_text = (
        f"{candidate_profile.get('resume_text', '')} "
        f"{' '.join(candidate_profile.get('skills_list', []))} "
        f"{candidate_profile.get('experience_years', 0)} years experience"
    )
    
    candidate_skills = [s.lower() for s in candidate_profile.get('skills_list', [])]
    
    for job in jobs:
        # 1. Compute NLP Text Similarity
        job_text = (
            f"{job.get('title', '')} {job.get('description', '')} "
            f"{job.get('skills_required', '')}"
        )
        
        score = 0.0
        if SKLEARN_AVAILABLE:
            try:
                vectorizer = TfidfVectorizer(stop_words='english')
                tfidf = vectorizer.fit_transform([candidate_text, job_text])
                score_matrix = cosine_similarity(tfidf[0:1], tfidf[1:2])
                score = float(score_matrix[0][0])
            except Exception as e:
                # Fallback to pure Python in case of fit_transform failure (e.g. empty text)
                score = compute_pure_python_similarity(candidate_text, job_text)
        else:
            score = compute_pure_python_similarity(candidate_text, job_text)
            
        # 2. Compute Skill Match Analysis
        job_skills_str = job.get('skills_required', '')
        if job_skills_str:
            job_skills = [s.strip().lower() for s in job_skills_str.split(',') if s.strip()]
        else:
            job_skills = []
            
        matched_skills = []
        missing_skills = []
        
        for js in job_skills:
            # Check if job skill is a substring or match in candidate's skills list
            if any(js in cs or cs in js for cs in candidate_skills):
                matched_skills.append(js.title())
            else:
                missing_skills.append(js.title())
                
        # Calculate a skill matching ratio
        if job_skills:
            skill_match_ratio = len(matched_skills) / len(job_skills)
        else:
            skill_match_ratio = 1.0
            
        # Adjust overall score to heavily weight required skill alignment
        # Combine TF-IDF similarity (60%) and explicit skill alignment (40%)
        final_score = (score * 0.6) + (skill_match_ratio * 0.4)
        
        # Scale score to a percentage range (0-100)
        match_percentage = round(final_score * 100)
        # Ensure range
        match_percentage = max(0, min(100, match_percentage))
        
        # 3. Formulate Career Growth Recommendations & Upskilling Insights
        growth_recommendations = []
        if missing_skills:
            growth_recommendations.append(
                f"To qualify for this position, we recommend upskilling in: {', '.join(missing_skills)}."
            )
            growth_recommendations.append(
                "Consider taking foundational online courses, working on personal projects, or reading documentation "
                f"focused on {missing_skills[0]} to close this skill gap."
            )
        else:
            growth_recommendations.append(
                "Excellent! You possess all the core skills listed for this position."
            )
            
        # Experience comparison
        cand_exp = candidate_profile.get('experience_years', 0)
        job_exp = job.get('experience_required', 0) or 0
        if cand_exp < job_exp:
            growth_recommendations.append(
                f"Note: This job requests {job_exp} years of experience, while your resume indicates around {cand_exp} years. "
                "Highlighting specific projects and leadership achievements in your application can help offset this difference."
            )
        else:
            growth_recommendations.append(
                f"Your {cand_exp} years of experience meets/exceeds the required {job_exp} years for this role."
            )
            
        # Predict career trajectory alignment
        if match_percentage >= 75:
            career_alignment = "Strong Fit - Recommended next step in your career path."
        elif match_percentage >= 50:
            career_alignment = "Potential Fit - Good transition role; requires minor upskilling."
        else:
            career_alignment = "Stretch Role - Significant upskilling recommended before applying."

        recommendations.append({
            "job_id": job.get('id'),
            "title": job.get('title'),
            "company": job.get('company'),
            "location": job.get('location'),
            "salary": job.get('salary'),
            "description": job.get('description'),
            "skills_required": job_skills_str,
            "experience_required": job_exp,
            "match_percentage": match_percentage,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "career_alignment": career_alignment,
            "growth_recommendations": growth_recommendations
        })
        
    # Sort recommendations by match percentage descending
    recommendations.sort(key=lambda x: x['match_percentage'], reverse=True)
    return recommendations

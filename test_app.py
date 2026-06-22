import unittest
import os
import tempfile
import json
from app import app, get_db_connection, init_db
from models.resume_parser import parse_resume
from models.job_matcher import get_job_recommendations

class TestSmartJobMatcher(unittest.TestCase):
    
    def setUp(self):
        # Configure app for testing
        app.config['TESTING'] = True
        # Use a temporary database for testing
        self.db_fd, app.config['DATABASE'] = tempfile.mkstemp()
        self.client = app.test_client()
        
        # Make sure database is initialized
        init_db()
        
        # Create a mock resume text file
        self.resume_fd, self.resume_path = tempfile.mkstemp(suffix=".txt")
        mock_resume_content = """
        John Doe
        Software Engineer
        Email: johndoe@example.com
        Phone: +1 555-0199
        Address: San Francisco, CA
        
        Professional Experience:
        Senior Python Developer | 2021 - Present
        - Designed REST APIs using Flask and Python.
        - Wrote SQL queries and structured database tables.
        - Automated workflows with Git and Docker.
        
        Software Engineer | 2019 - 2021
        - Managed Kubernetes deployments on AWS.
        - Implemented React frontend modules.
        
        Total Experience: 5+ years of experience.
        
        Skills:
        Python, JavaScript, Flask, SQL, React, Docker, Kubernetes, AWS, Git, Communication.
        """
        with os.fdopen(self.resume_fd, 'w') as f:
            f.write(mock_resume_content)

    def tearDown(self):
        # Close database and remove temp files
        os.close(self.db_fd)
        try:
            os.unlink(app.config['DATABASE'])
        except OSError:
            pass
            
        try:
            os.unlink(self.resume_path)
        except OSError:
            pass

    def test_resume_parser(self):
        """Test resume parser accurately extracts contact details, skills, and experience."""
        result = parse_resume(self.resume_path)
        
        self.assertEqual(result['name'], "John Doe")
        self.assertEqual(result['email'], "johndoe@example.com")
        self.assertEqual(result['phone'], "+1 555-0199")
        self.assertIn("Python", result['skills_list'])
        self.assertIn("Flask", result['skills_list'])
        self.assertIn("SQL", result['skills_list'])
        self.assertIn("Git", result['skills_list'])
        self.assertIn("React", result['skills_list'])
        self.assertEqual(result['experience_years'], 5)

    def test_job_matcher(self):
        """Test job matcher returns correctly structured recommendations sorted by match percentage."""
        candidate_profile = {
            "resume_text": "I am a Python developer with SQL, Git, and Flask experience.",
            "skills_list": ["Python", "Flask", "SQL", "Git"],
            "experience_years": 3
        }
        
        jobs = [
            {
                "id": 1,
                "title": "Python Developer",
                "company": "Tech Corp",
                "description": "Looking for a Python developer experienced in Flask and Git databases.",
                "skills_required": "Python, Flask, SQL, Git",
                "experience_required": 2,
                "location": "Remote",
                "salary": "$50k"
            },
            {
                "id": 2,
                "title": "Digital Marketer",
                "company": "Agency",
                "description": "Run SEO campaigns and social media channels.",
                "skills_required": "Digital Marketing, SEO, Social Media",
                "experience_required": 1,
                "location": "London",
                "salary": "$40k"
            }
        ]
        
        recommendations = get_job_recommendations(candidate_profile, jobs)
        
        self.assertEqual(len(recommendations), 2)
        # Python Developer should match much higher than Digital Marketer
        self.assertEqual(recommendations[0]['title'], "Python Developer")
        self.assertGreater(recommendations[0]['match_percentage'], recommendations[1]['match_percentage'])
        self.assertIn("Python", recommendations[0]['matched_skills'])
        self.assertIn("Seo", recommendations[1]['missing_skills'])
        self.assertTrue(len(recommendations[0]['growth_recommendations']) > 0)

    def test_endpoints(self):
        """Test Flask server GET/POST endpoints."""
        # 1. Test index page loads
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        
        # 2. Test fetching job list
        response = self.client.get('/api/jobs')
        self.assertEqual(response.status_code, 200)
        jobs = json.loads(response.data)
        self.assertTrue(len(jobs) > 0)
        
        # 3. Test posting a new job
        new_job = {
            "title": "Junior Data Scientist",
            "company": "GreenPlanet AI",
            "description": "Analyze climate databases and construct Machine Learning forecasting models.",
            "skills_required": "Python, Machine Learning, Data Science, SQL",
            "experience_required": 1,
            "location": "Berlin, Germany",
            "salary": "€45,000 / year"
        }
        response = self.client.post('/api/jobs', 
                                   data=json.dumps(new_job), 
                                   content_type='application/json')
        self.assertEqual(response.status_code, 201)
        res_data = json.loads(response.data)
        self.assertIn("job_id", res_data)
        
        # 4. Test candidate match profile recalculation
        cand_profile = {
            "name": "Alex Mercer",
            "email": "alex@mercer.com",
            "phone": "555-123-4567",
            "skills_list": ["Python", "React", "Git"],
            "experience_years": 2,
            "resume_text": "Experienced web developer building Python apps and React UI panels."
        }
        response = self.client.post('/api/match', 
                                   data=json.dumps(cand_profile), 
                                   content_type='application/json')
        self.assertEqual(response.status_code, 200)
        match_data = json.loads(response.data)
        self.assertIn("recommendations", match_data)
        self.assertTrue(len(match_data['recommendations']) > 0)

if __name__ == '__main__':
    unittest.main()

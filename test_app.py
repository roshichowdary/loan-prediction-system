import unittest
import json
import os
from app import app, db, User, LoanApplication

class LoanSystemTestCase(unittest.TestCase):
    def setUp(self):
        # Configure app for testing
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:' # Use in-memory SQLite for speed and isolation
        app.config['WTF_CSRF_ENABLED'] = False
        
        self.client = app.test_client()
        
        # Setup tables
        with app.app_context():
            db.create_all()
            
            # Create a test admin user
            admin = User(username='test_admin', email='admin@test.com', full_name='Test Admin', role='admin')
            admin.set_password('adminpass')
            
            # Create a test standard user
            user = User(username='test_user', email='user@test.com', full_name='Test User', role='user')
            user.set_password('userpass')
            
            db.session.add(admin)
            db.session.add(user)
            db.session.commit()
            
            self.user_id = user.id
            self.admin_id = admin.id

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def login(self, username, password):
        return self.client.post('/login', data=dict(
            username=username,
            password=password
        ), follow_redirects=True)

    def logout(self):
        return self.client.get('/logout', follow_redirects=True)

    def test_user_authentication(self):
        # Test successful login
        response = self.login('test_user', 'userpass')
        self.assertIn(b'Dashboard', response.data)
        
        # Test logout
        response = self.logout()
        self.assertIn(b'Log In', response.data)
        
        # Test invalid login credentials
        response = self.login('test_user', 'wrongpass')
        self.assertIn(b'Invalid username or password', response.data)

    def test_user_registration(self):
        # Register a new user
        response = self.client.post('/register', data=dict(
            username='new_user',
            email='new@test.com',
            password='newpass',
            full_name='New User'
        ), follow_redirects=True)
        
        self.assertIn(b'Dashboard', response.data)
        
        # Verify user exists in database
        with app.app_context():
            user = User.query.filter_by(username='new_user').first()
            self.assertIsNotNone(user)
            self.assertEqual(user.full_name, 'New User')

    def test_prediction_api(self):
        # Login standard user
        self.login('test_user', 'userpass')
        
        # Payload for prediction
        payload = {
            'gender': 'Male',
            'married': 'Yes',
            'dependents': '0',
            'education': 'Graduate',
            'self_employed': 'No',
            'applicant_income': 5800,
            'coapplicant_income': 0,
            'loan_amount': 150,
            'loan_amount_term': 360,
            'credit_history': 1.0,
            'property_area': 'Urban'
        }
        
        response = self.client.post('/api/predict', 
                                    data=json.dumps(payload),
                                    content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn(data['prediction'], ['Y', 'N'])
        self.assertGreaterEqual(data['probability'], 0.0)
        self.assertLessEqual(data['probability'], 1.0)
        
        # Check record inserted in DB
        with app.app_context():
            app_record = LoanApplication.query.filter_by(user_id=self.user_id).first()
            self.assertIsNotNone(app_record)
            self.assertEqual(app_record.loan_amount, 150.0)
            self.assertEqual(app_record.property_area, 'Urban')

    def test_dashboard_stats_api(self):
        self.login('test_user', 'userpass')
        
        # Add a test application
        with app.app_context():
            app_record = LoanApplication(
                user_id=self.user_id,
                gender='Male',
                married='No',
                dependents='1',
                education='Graduate',
                self_employed='No',
                applicant_income=4000,
                coapplicant_income=0,
                loan_amount=100,
                loan_amount_term=360,
                credit_history=1.0,
                property_area='Rural',
                predicted_status='Y',
                probability=0.85,
                admin_status='Approved'
            )
            db.session.add(app_record)
            db.session.commit()
            
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(data['total'], 1)
        self.assertEqual(data['approved'], 1)
        self.assertEqual(data['approval_rate'], 100.0)
        self.assertEqual(data['property_area']['Rural'], 1)

    def test_report_generation(self):
        self.login('test_user', 'userpass')
        
        # Add test application
        with app.app_context():
            app_record = LoanApplication(
                user_id=self.user_id,
                gender='Female',
                married='Yes',
                dependents='2',
                education='Not Graduate',
                self_employed='No',
                applicant_income=3000,
                coapplicant_income=1500,
                loan_amount=120,
                loan_amount_term=360,
                credit_history=0.0,
                property_area='Semiurban',
                predicted_status='N',
                probability=0.15,
                admin_status='Rejected'
            )
            db.session.add(app_record)
            db.session.commit()
            app_id = app_record.id
            
        # Get PDF Report
        response = self.client.get(f'/report/{app_id}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Content-Type'], 'application/pdf')
        self.assertTrue(response.data.startswith(b'%PDF')) # PDF file signature

    def test_admin_overrides(self):
        # Add test application for standard user
        with app.app_context():
            app_record = LoanApplication(
                user_id=self.user_id,
                gender='Female',
                married='No',
                dependents='0',
                education='Graduate',
                self_employed='Yes',
                applicant_income=8000,
                coapplicant_income=0,
                loan_amount=200,
                loan_amount_term=360,
                credit_history=1.0,
                predicted_status='Y',
                probability=0.9,
                admin_status='Pending',
                property_area='Urban'
            )
            db.session.add(app_record)
            db.session.commit()
            app_id = app_record.id

        # Attempt override with non-admin (should redirect or fail)
        self.login('test_user', 'userpass')
        response = self.client.post('/api/admin/update_status', 
                                    data=json.dumps({'application_id': app_id, 'status': 'Approved'}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 302) # Redirects to dashboard (unauthorized)
        
        # Login admin and override
        self.logout()
        self.login('test_admin', 'adminpass')
        response = self.client.post('/api/admin/update_status', 
                                    data=json.dumps({'application_id': app_id, 'status': 'Approved'}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        
        # Verify database updated
        with app.app_context():
            updated_record = db.session.get(LoanApplication, app_id)
            self.assertEqual(updated_record.admin_status, 'Approved')

if __name__ == '__main__':
    unittest.main()

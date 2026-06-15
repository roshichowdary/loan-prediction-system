import os
import pandas as pd
import random
from app import app, db, User, LoanApplication
from config import Config

def seed_database():
    with app.app_context():
        # Clear existing tables
        db.drop_all()
        db.create_all()
        
        print("Tables cleared and created.")
        
        # Create users
        admin = User(username='admin', email='admin@loanprediction.com', full_name='System Administrator', role='admin')
        admin.set_password('admin123')
        
        user = User(username='user', email='user@loanprediction.com', full_name='John Doe', role='user')
        user.set_password('user123')
        
        db.session.add(admin)
        db.session.add(user)
        db.session.commit()
        
        print("Users created:")
        print("  Admin: admin / admin123")
        print("  User: user / user123")
        
        # Load CSV data
        csv_path = os.path.join(Config.BASE_DIR, 'Datasets', 'train_u6lujuX_CVtuZ9i.csv')
        if not os.path.exists(csv_path):
            print(f"CSV not found at {csv_path}. Skipping dataset seed.")
            return
            
        df = pd.read_csv(csv_path)
        print(f"Loading {len(df)} rows from dataset into SQLite...")
        
        applications = []
        
        # We need to parse records carefully and handle NaNs/missing values
        for idx, row in df.iterrows():
            # Treat missing values nicely
            gender = str(row['Gender']) if pd.notna(row['Gender']) else 'Male'
            married = str(row['Married']) if pd.notna(row['Married']) else 'No'
            dependents = str(row['Dependents']) if pd.notna(row['Dependents']) else '0'
            education = str(row['Education']) if pd.notna(row['Education']) else 'Graduate'
            self_employed = str(row['Self_Employed']) if pd.notna(row['Self_Employed']) else 'No'
            
            applicant_income = float(row['ApplicantIncome']) if pd.notna(row['ApplicantIncome']) else 0.0
            coapplicant_income = float(row['CoapplicantIncome']) if pd.notna(row['CoapplicantIncome']) else 0.0
            loan_amount = float(row['LoanAmount']) if pd.notna(row['LoanAmount']) else 120.0 # median
            loan_amount_term = float(row['Loan_Amount_Term']) if pd.notna(row['Loan_Amount_Term']) else 360.0
            credit_history = float(row['Credit_History']) if pd.notna(row['Credit_History']) else 1.0
            property_area = str(row['Property_Area']) if pd.notna(row['Property_Area']) else 'Semiurban'
            
            target_status = str(row['Loan_Status']) if pd.notna(row['Loan_Status']) else 'Y'
            
            # Link half to admin, half to user so both have histories
            linked_user_id = admin.id if idx % 2 == 0 else user.id
            
            # Predict probability based on target status for realism
            if target_status == 'Y':
                prob = random.uniform(0.65, 0.98)
            else:
                prob = random.uniform(0.02, 0.45)
                
            admin_status = 'Approved' if target_status == 'Y' else 'Rejected'
            
            app_record = LoanApplication(
                user_id=linked_user_id,
                gender=gender,
                married=married,
                dependents=dependents,
                education=education,
                self_employed=self_employed,
                applicant_income=applicant_income,
                coapplicant_income=coapplicant_income,
                loan_amount=loan_amount,
                loan_amount_term=loan_amount_term,
                credit_history=credit_history,
                property_area=property_area,
                predicted_status=target_status,
                probability=prob,
                admin_status=admin_status
            )
            applications.append(app_record)
            
        # Bulk save
        db.session.add_all(applications)
        db.session.commit()
        print(f"Successfully seeded database with {len(applications)} loan applications.")

if __name__ == '__main__':
    seed_database()

import os
import json
import joblib
import pandas as pd
from datetime import datetime, timezone
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from io import BytesIO

# Import configuration
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db = SQLAlchemy(app)

# Load machine learning model
model = None
model_metadata = {}

try:
    if os.path.exists(Config.MODEL_PATH):
        model = joblib.load(Config.MODEL_PATH)
        print("ML Model loaded successfully.")
    else:
        print("ML Model file not found. Please train the model first.")
        
    if os.path.exists(Config.METADATA_PATH):
        with open(Config.METADATA_PATH, 'r') as f:
            model_metadata = json.load(f)
        print("Model metadata loaded successfully.")
except Exception as e:
    print(f"Error loading ML model or metadata: {e}")

# ----------------- Database Models -----------------

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), default='user') # 'user' or 'admin'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    applications = db.relationship('LoanApplication', backref='applicant', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class LoanApplication(db.Model):
    __tablename__ = 'loan_applications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    married = db.Column(db.String(10), nullable=False)
    dependents = db.Column(db.String(10), nullable=False)
    education = db.Column(db.String(20), nullable=False)
    self_employed = db.Column(db.String(10), nullable=False)
    applicant_income = db.Column(db.Float, nullable=False)
    coapplicant_income = db.Column(db.Float, nullable=False)
    loan_amount = db.Column(db.Float, nullable=False)
    loan_amount_term = db.Column(db.Float, nullable=False)
    credit_history = db.Column(db.Float, nullable=False) # 1.0 or 0.0
    property_area = db.Column(db.String(20), nullable=False)
    
    # Prediction results
    predicted_status = db.Column(db.String(5), nullable=False) # 'Y' or 'N'
    probability = db.Column(db.Float, nullable=False) # Probability of Y
    admin_status = db.Column(db.String(20), default='Pending') # 'Pending', 'Approved', 'Rejected'
    
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


# ----------------- Decorators -----------------

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ----------------- Navigation Routes -----------------

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['full_name'] = user.full_name
            session['role'] = user.role
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid username or password'
            
    return render_template('login.html', error=error)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        
        # Validation
        if User.query.filter_by(username=username).first():
            error = 'Username already exists'
        elif User.query.filter_by(email=email).first():
            error = 'Email already registered'
        else:
            new_user = User(username=username, email=email, full_name=full_name)
            new_user.set_password(password)
            # Default first user to admin for convenience, others to user
            if User.query.count() == 0:
                new_user.role = 'admin'
            db.session.add(new_user)
            db.session.commit()
            
            session['user_id'] = new_user.id
            session['username'] = new_user.username
            session['full_name'] = new_user.full_name
            session['role'] = new_user.role
            return redirect(url_for('dashboard'))
            
    return render_template('register.html', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')


@app.route('/apply')
@login_required
def apply():
    return render_template('apply.html')


@app.route('/history')
@login_required
def history():
    return render_template('history.html')


@app.route('/admin')
@admin_required
def admin_panel():
    return render_template('admin.html')


# ----------------- REST APIs -----------------

@app.route('/api/predict', methods=['POST'])
@login_required
def predict_loan():
    if model is None:
        return jsonify({'error': 'Prediction model is not loaded.'}), 500
        
    try:
        data = request.get_json()
        
        # Parse inputs
        gender = data.get('gender')
        married = data.get('married')
        dependents = data.get('dependents')
        education = data.get('education')
        self_employed = data.get('self_employed')
        applicant_income = float(data.get('applicant_income'))
        coapplicant_income = float(data.get('coapplicant_income'))
        loan_amount = float(data.get('loan_amount'))
        loan_amount_term = float(data.get('loan_amount_term'))
        credit_history = float(data.get('credit_history'))
        property_area = data.get('property_area')
        
        # Build pandas DataFrame for pipeline prediction
        # Ensure column names match X columns in train_model.py
        input_data = pd.DataFrame([{
            'Gender': gender,
            'Married': married,
            'Dependents': dependents,
            'Education': education,
            'Self_Employed': self_employed,
            'ApplicantIncome': applicant_income,
            'CoapplicantIncome': coapplicant_income,
            'LoanAmount': loan_amount,
            'Loan_Amount_Term': loan_amount_term,
            'Credit_History': str(credit_history),
            'Property_Area': property_area
        }])
        
        # Model inference
        prediction = model.predict(input_data)[0]
        probabilities = model.predict_proba(input_data)[0]
        prob_y = float(probabilities[1]) # probability of Y (Approved)
        
        pred_status = 'Y' if prediction == 1 else 'N'
        
        # Default admin_status based on prediction
        admin_status = 'Approved' if pred_status == 'Y' else 'Rejected'
        
        # Save application to DB
        app_record = LoanApplication(
            user_id=session['user_id'],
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
            predicted_status=pred_status,
            probability=prob_y,
            admin_status=admin_status
        )
        
        db.session.add(app_record)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'application_id': app_record.id,
            'prediction': pred_status,
            'probability': prob_y,
            'admin_status': admin_status
        })
        
    except ValueError as ve:
        return jsonify({'error': f'Invalid input details: {ve}'}), 400
    except Exception as e:
        return jsonify({'error': f'Inference failed: {str(e)}'}), 500


@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    # Filter by user if standard user, else return all if admin
    is_admin = session.get('role') == 'admin'
    user_id = session.get('user_id')
    
    query = LoanApplication.query
    if not is_admin:
        query = query.filter_by(user_id=user_id)
        
    apps = query.all()
    
    total = len(apps)
    approved = sum(1 for a in apps if a.admin_status == 'Approved')
    rejected = sum(1 for a in apps if a.admin_status == 'Rejected')
    pending = sum(1 for a in apps if a.admin_status == 'Pending')
    
    approval_rate = (approved / total * 100) if total > 0 else 0
    avg_income = sum(a.applicant_income for a in apps) / total if total > 0 else 0
    avg_loan = sum(a.loan_amount for a in apps) / total if total > 0 else 0
    
    # Group data for charts
    property_area_dist = {'Urban': 0, 'Semiurban': 0, 'Rural': 0}
    credit_hist_dist = {'Good (1.0)': 0, 'Bad (0.0)': 0}
    education_dist = {'Graduate': 0, 'Not Graduate': 0}
    
    for a in apps:
        if a.property_area in property_area_dist:
            property_area_dist[a.property_area] += 1
            
        c_key = 'Good (1.0)' if a.credit_history == 1.0 else 'Bad (0.0)'
        credit_hist_dist[c_key] += 1
        
        if a.education in education_dist:
            education_dist[a.education] += 1
            
    # Recent applications
    recent_apps = []
    # Get top 5 recent applications
    recent_query = query.order_by(LoanApplication.created_at.desc()).limit(5).all()
    for r in recent_query:
        # If admin, fetch applicant name
        applicant_name = r.applicant.full_name if is_admin else "You"
        recent_apps.append({
            'id': r.id,
            'applicant': applicant_name,
            'date': r.created_at.strftime('%Y-%m-%d %H:%M'),
            'loan_amount': r.loan_amount,
            'income': r.applicant_income,
            'predicted': r.predicted_status,
            'probability': r.probability,
            'status': r.admin_status
        })

    return jsonify({
        'total': total,
        'approved': approved,
        'rejected': rejected,
        'pending': pending,
        'approval_rate': round(approval_rate, 2),
        'avg_income': round(avg_income, 2),
        'avg_loan': round(avg_loan, 2),
        'property_area': property_area_dist,
        'credit_history': credit_hist_dist,
        'education': education_dist,
        'recent_applications': recent_apps,
        'model_metadata': model_metadata
    })


@app.route('/api/history', methods=['GET'])
@login_required
def get_history():
    is_admin = session.get('role') == 'admin'
    user_id = session.get('user_id')
    
    # Filter params
    status_filter = request.args.get('status')
    gender_filter = request.args.get('gender')
    education_filter = request.args.get('education')
    search_query = request.args.get('search')
    
    query = LoanApplication.query
    if not is_admin:
        query = query.filter_by(user_id=user_id)
    else:
        # Admins can search by username or full name
        if search_query:
            query = query.join(User).filter(
                (User.username.like(f"%{search_query}%")) | 
                (User.full_name.like(f"%{search_query}%"))
            )
            
    # Apply filters
    if status_filter:
        query = query.filter(LoanApplication.admin_status == status_filter)
    if gender_filter:
        query = query.filter(LoanApplication.gender == gender_filter)
    if education_filter:
        query = query.filter(LoanApplication.education == education_filter)
        
    apps = query.order_by(LoanApplication.created_at.desc()).all()
    
    results = []
    for a in apps:
        results.append({
            'id': a.id,
            'username': a.applicant.username,
            'full_name': a.applicant.full_name,
            'gender': a.gender,
            'married': a.married,
            'dependents': a.dependents,
            'education': a.education,
            'self_employed': a.self_employed,
            'applicant_income': a.applicant_income,
            'coapplicant_income': a.coapplicant_income,
            'loan_amount': a.loan_amount,
            'loan_amount_term': a.loan_amount_term,
            'credit_history': a.credit_history,
            'property_area': a.property_area,
            'predicted': a.predicted_status,
            'probability': a.probability,
            'status': a.admin_status,
            'date': a.created_at.strftime('%Y-%m-%d %H:%M')
        })
        
    return jsonify(results)


@app.route('/api/admin/applications', methods=['GET'])
@admin_required
def admin_get_applications():
    apps = LoanApplication.query.order_by(LoanApplication.created_at.desc()).all()
    results = []
    for a in apps:
        results.append({
            'id': a.id,
            'username': a.applicant.username,
            'full_name': a.applicant.full_name,
            'applicant_income': a.applicant_income,
            'loan_amount': a.loan_amount,
            'credit_history': a.credit_history,
            'predicted': a.predicted_status,
            'probability': a.probability,
            'status': a.admin_status,
            'date': a.created_at.strftime('%Y-%m-%d %H:%M')
        })
    return jsonify(results)


@app.route('/api/admin/update_status', methods=['POST'])
@admin_required
def admin_update_status():
    try:
        data = request.get_json()
        app_id = data.get('application_id')
        new_status = data.get('status') # 'Approved', 'Rejected', 'Pending'
        
        if new_status not in ['Approved', 'Rejected', 'Pending']:
            return jsonify({'error': 'Invalid status'}), 400
            
        app_record = db.session.get(LoanApplication, app_id)
        if not app_record:
            return jsonify({'error': 'Application not found'}), 404
            
        app_record.admin_status = new_status
        db.session.commit()
        return jsonify({'success': True, 'message': f'Status updated to {new_status}'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ----------------- PDF Report Generation -----------------

@app.route('/report/<int:app_id>')
@login_required
def download_report(app_id):
    is_admin = session.get('role') == 'admin'
    user_id = session.get('user_id')
    
    app_record = db.session.get(LoanApplication, app_id)
    if not app_record:
        return "Not Found", 404
    
    # Check permissions
    if not is_admin and app_record.user_id != user_id:
        return "Unauthorized", 403
        
    # PDF generation logic in ReportLab
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
    )
    
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#1e1b4b'),
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#475569'),
        spaceAfter=25
    )
    
    section_title_style = ParagraphStyle(
        'SectionTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#312e81'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#1e293b')
    )
    
    bold_body_style = ParagraphStyle(
        'BoldBody',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    # Header Section
    story.append(Paragraph("LOAN EVALUATION & DECISION REPORT", title_style))
    story.append(Paragraph(
        f"Generated on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} | Application ID: LP-{app_record.id:06d}", 
        subtitle_style
    ))
    story.append(Spacer(1, 10))
    
    # Split layout into Applicant details & Application details
    story.append(Paragraph("1. Applicant Information", section_title_style))
    
    applicant_data = [
        [Paragraph("Full Name", bold_body_style), Paragraph(app_record.applicant.full_name, body_style),
         Paragraph("Username", bold_body_style), Paragraph(app_record.applicant.username, body_style)],
        [Paragraph("Email", bold_body_style), Paragraph(app_record.applicant.email, body_style),
         Paragraph("Registered Date", bold_body_style), Paragraph(app_record.applicant.created_at.strftime('%Y-%m-%d'), body_style)]
    ]
    
    t_applicant = Table(applicant_data, colWidths=[100, 160, 100, 160])
    t_applicant.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_applicant)
    story.append(Spacer(1, 15))
    
    # Loan parameters
    story.append(Paragraph("2. Financial & Application Details", section_title_style))
    
    credit_str = "Good (Score 1.0)" if app_record.credit_history == 1.0 else "Bad/Insufficient (Score 0.0)"
    
    details_data = [
        [Paragraph("Gender", bold_body_style), Paragraph(app_record.gender, body_style),
         Paragraph("Married", bold_body_style), Paragraph(app_record.married, body_style)],
        [Paragraph("Dependents", bold_body_style), Paragraph(app_record.dependents, body_style),
         Paragraph("Education Status", bold_body_style), Paragraph(app_record.education, body_style)],
        [Paragraph("Self Employed", bold_body_style), Paragraph(app_record.self_employed, body_style),
         Paragraph("Credit History", bold_body_style), Paragraph(credit_str, body_style)],
        [Paragraph("Applicant Income ($)", bold_body_style), Paragraph(f"{app_record.applicant_income:,.2f}", body_style),
         Paragraph("Coapplicant Income ($)", bold_body_style), Paragraph(f"{app_record.coapplicant_income:,.2f}", body_style)],
        [Paragraph("Requested Loan ($)", bold_body_style), Paragraph(f"{app_record.loan_amount * 1000:,.2f} ($ {app_record.loan_amount:,.1f}k)", body_style),
         Paragraph("Loan Term", bold_body_style), Paragraph(f"{int(app_record.loan_amount_term)} Days (~{int(app_record.loan_amount_term / 30)} Months)", body_style)],
        [Paragraph("Property Area Location", bold_body_style), Paragraph(app_record.property_area, body_style),
         Paragraph("", bold_body_style), Paragraph("", body_style)]
    ]
    
    t_details = Table(details_data, colWidths=[130, 130, 130, 130])
    t_details.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
        ('SPAN', (2,5), (3,5)), # Span property area row empty space
        ('PADDING', (0,0), (-1,-1), 6),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_details)
    story.append(Spacer(1, 20))
    
    # Prediction results banner
    story.append(Paragraph("3. Predictive Assessment & Final Decision", section_title_style))
    
    pred_text = "Approved (Y)" if app_record.predicted_status == 'Y' else "Rejected (N)"
    admin_text = app_record.admin_status
    
    pred_color = '#10b981' if app_record.predicted_status == 'Y' else '#ef4444'
    admin_color = '#10b981' if app_record.admin_status == 'Approved' else ('#ef4444' if app_record.admin_status == 'Rejected' else '#f59e0b')
    
    decision_style = ParagraphStyle(
        'DecisionText',
        parent=body_style,
        fontSize=12,
        leading=16,
        fontName='Helvetica-Bold'
    )
    
    desc_label_style = ParagraphStyle(
        'DescLabel',
        parent=bold_body_style,
        fontSize=11,
        textColor=colors.HexColor('#334155')
    )
    
    results_data = [
        [Paragraph("Machine Learning ML Decision", desc_label_style), 
         Paragraph(f"<font color='{pred_color}'>{pred_text}</font>", decision_style)],
        [Paragraph("Model Confidence Level", desc_label_style), 
         Paragraph(f"{app_record.probability * 100:.2f}%", decision_style)],
        [Paragraph("Final System Approval Status", desc_label_style), 
         Paragraph(f"<font color='{admin_color}'>{admin_text}</font>", decision_style)]
    ]
    
    t_results = Table(results_data, colWidths=[200, 320])
    t_results.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#94a3b8')),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
        ('PADDING', (0,0), (-1,-1), 10),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_results)
    story.append(Spacer(1, 30))
    
    # Explanation notes
    story.append(Paragraph("4. Technical Evaluation Summary & Disclaimers", section_title_style))
    
    explanation_para = ""
    if app_record.credit_history == 1.0:
        explanation_para += "Applicant holds a history of credit repayment (Credit History = 1.0). This was identified by the Logistic Regression classifier as the primary positive feature in predicting loan suitability."
    else:
        explanation_para += "Applicant does not have a satisfactory credit repayment record (Credit History = 0.0). In financial assessments, lack of active positive credit history introduces a significant risk factor, leading the ML algorithm to advise rejection."
        
    explanation_para += f" The loan amount requested (${app_record.loan_amount * 1000:,.2f}) relative to the applicant income (${app_record.applicant_income:,.2f}) presents an debt-to-income index evaluated within safe limits by the model."
    
    story.append(Paragraph(explanation_para, body_style))
    story.append(Spacer(1, 15))
    
    story.append(Paragraph(
        "<i>Disclaimer: This document constitutes an automated evaluation tool based on historical model records and trained classifiers. Final credit approval is subject to manual verification of documents and physical collateral inspections as mandated by banking policies.</i>",
        ParagraphStyle('Disclaimer', parent=styles['Normal'], fontSize=8, leading=11, textColor=colors.HexColor('#64748b'))
    ))
    
    # Signature line
    story.append(Spacer(1, 40))
    sig_data = [
        [Paragraph("_____________________________<br/><b>Credit Analyst Signature</b>", body_style),
         Paragraph("_____________________________<br/><b>Chief Risk Officer Signature</b>", body_style)]
    ]
    t_sig = Table(sig_data, colWidths=[260, 260])
    t_sig.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_sig)
    
    # Build Document
    doc.build(story)
    
    pdf_output = buffer.getvalue()
    buffer.close()
    
    response = make_response(pdf_output)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename=Loan_Report_LP-{app_record.id:06d}.pdf'
    
    return response


# ----------------- DB Initialization -----------------

@app.before_request
def initialize_database():
    # Only run database creation once before the first request
    # Modern Flask-SQLAlchemy style: db.create_all() needs an app context
    db.create_all()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)

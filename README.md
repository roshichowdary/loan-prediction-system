# 🏠 Loan Prediction & Credit Management System (LPMS)

An industry-level, production-ready **Loan Prediction Management System** utilizing machine learning to evaluate loan applicant parameters, predict credit approvals, manage audit workflows, and generate professional compliance PDF reports.

This project is structured as a professional, final-year college/university level application.

---

## 🚀 Key Features

1. **Analytical Dashboard**:
   - Dynamic KPIs (Total Submissions, System Approval Rate, Avg Loan Value, etc.).
   - Interactive data visualizations with **Chart.js** detailing geographic splits, credit history ratios, and education demographics.
   - Dynamic **Machine Learning Feature Importance Chart** parsed directly from model metadata.
2. **Session-Based Authentication**:
   - Secure sign-up and log-in mechanisms using session variables.
   - Password hashing and encryption validation via `werkzeug.security`.
3. **Application Intake Wizard**:
   - Multi-step wizard form with client-side form validations.
   - Animated SVG circular gauge illustrating the model's approval probability.
4. **Compliance PDF Report Generation**:
   - Professional, print-ready PDF assessment reports generated server-side using the **ReportLab** library.
   - Detailed applicant logs, model explanations, confidence metrics, and signature sections.
5. **Administrative Override Dashboard**:
   - Exclusive toggle view for Admin roles.
   - Full tabular audit log search.
   - Administrative decision overrides (manually override the ML prediction status).
6. **Robust Data Logging & Export**:
   - Client-side UTF-8 BOM CSV export for database analytics.
   - Dynamic query-string filtering (by status, gender, education, etc.).
7. **Automated Testing Suite**:
   - Complete endpoint and authentication validation via `unittest`.

---

## 📊 Machine Learning Performance

We evaluated multiple classifiers on the preprocessed Loan dataset:
- **Logistic Regression**: **86.18% Accuracy** | **0.9081 F1-Score** | **0.8526 ROC-AUC** (Selected)
- **Random Forest**: 83.74% Accuracy | 0.8901 F1-Score | 0.8009 ROC-AUC
- **Gradient Boosting**: 82.11% Accuracy | 0.8778 F1-Score | 0.7585 ROC-AUC

*Note: Preprocessing includes median imputation for numerical data, mode imputation for categorical attributes, standard scaling, and one-hot encoding integrated into a serialized Scikit-Learn pipeline.*

---

## 📁 Project Directory Structure

```
loan-prediction-system/
├── app.py                     # Flask web app entry & API router
├── config.py                  # Environment and database configuration
├── requirements.txt           # Python library dependencies
├── seed_db.py                 # SQLite database seeder (seeds 614 CSV rows)
├── test_app.py                # Automated integration test suite
├── database.db                # Auto-created SQLite relational database
├── Datasets/
│   ├── train_u6lujuX_CVtuZ9i.csv  # Historical training dataset
│   └── test_Y3wMUE5_7gLdaTN.csv   # Unlabeled testing dataset
├── model/
│   ├── train_model.py         # ML preprocessing & pipeline training script
│   ├── loan_predictor.pkl     # Serialized Scikit-Learn trained pipeline
│   └── model_metadata.json    # Accuracy scores and feature importances
├── static/
│   ├── css/
│   │   └── style.css          # Vanilla CSS responsive design & theme styling
│   └── js/
│       ├── auth.js            # Authentication pages helper
│       ├── dashboard.js       # Chart.js initialization & stats loader
│       ├── form.js            # Wizard form controller & circular gauge animator
│       └── history.js         # Table loading, search filters, and CSV exporter
└── templates/
    ├── base.html              # Layout template (nav, sidebar, theme toggles)
    ├── login.html             # Login screen
    ├── register.html          # Account registration screen
    ├── dashboard.html         # Main metrics dashboard
    ├── apply.html             # Loan application wizard
    ├── history.html           # Prediction history logs
    └── admin.html             # Admin override dashboard
```

---

## 🛠️ Installation & Setup Instructions

### 1. Clone & Navigate
Ensure you have Python 3.10+ installed on your system. Navigate to the project directory:
```bash
cd Loan-Prediction-with-Machine-Learning-master
```

### 2. Install Dependencies
Install all required python libraries using pip:
```bash
pip install -r requirements.txt
```

### 3. Run Automated Tests
Verify that all system modules and endpoints work seamlessly on your environment:
```bash
python test_app.py
```
*(You should see `Ran 6 tests in ... OK` indicating full compatibility).*

### 4. (Optional) Re-Train the ML Model
To re-run the pipeline evaluation and export the trained model & feature importances:
```bash
python model/train_model.py
```

### 5. Initialize and Seed the Database
Populate your SQLite database with default users and all historical records from the dataset:
```bash
python seed_db.py
```
This command does the following:
- Creates the SQLite database tables.
- Seeds **614 real loan applications** from the historical CSV file.
- Registers default testing credentials.

### 6. Start the Web Server
Launch the Flask development server:
```bash
python app.py
```
Open your browser and navigate to: `http://127.0.0.1:5000`

---

## 🔑 Default Credentials

To showcase the role-based dashboard views, log in using the following default accounts:

### 👨‍💼 System Administrator Account
- **Username**: `admin`
- **Password**: `admin123`
- *Access*: Can view all applications, run manual overrides, export full CSV logs, and view system statistics.

### 👤 Standard Customer Account
- **Username**: `user`
- **Password**: `user123`
- *Access*: Can run personal loan predictions, view personal submission history, and download individual PDF assessment reports.

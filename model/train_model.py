import os
import json
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

# Set paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, '..', 'Datasets', 'train_u6lujuX_CVtuZ9i.csv')
MODEL_SAVE_PATH = os.path.join(BASE_DIR, 'loan_predictor.pkl')
METADATA_SAVE_PATH = os.path.join(BASE_DIR, 'model_metadata.json')

def train_pipeline():
    print("Loading dataset...")
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Training dataset not found at: {DATA_PATH}")

    # Load data
    df = pd.read_csv(DATA_PATH)
    
    # Preprocess Target
    df['Loan_Status'] = df['Loan_Status'].map({'Y': 1, 'N': 0})
    
    # Split features and target
    X = df.drop(columns=['Loan_ID', 'Loan_Status'])
    y = df['Loan_Status']
    
    # Define features
    num_cols = ['ApplicantIncome', 'CoapplicantIncome', 'LoanAmount', 'Loan_Amount_Term']
    cat_cols = ['Gender', 'Married', 'Dependents', 'Education', 'Self_Employed', 'Credit_History', 'Property_Area']
    
    # We must treat Credit_History as a category for encoding, even if it's numeric in the CSV
    X['Credit_History'] = X['Credit_History'].astype(str)
    
    # Split into train and test sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Preprocessing pipelines
    num_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler())
    ])
    
    cat_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('onehot', OneHotEncoder(handle_unknown='ignore'))
    ])
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', num_transformer, num_cols),
            ('cat', cat_transformer, cat_cols)
        ]
    )
    
    # Classifiers to compare
    models = {
        'Logistic Regression': LogisticRegression(random_state=42, max_iter=1000),
        'Random Forest': RandomForestClassifier(random_state=42, n_estimators=150, max_depth=10, min_samples_split=5),
        'Gradient Boosting': GradientBoostingClassifier(random_state=42, n_estimators=100, learning_rate=0.05, max_depth=5)
    }
    
    best_f1 = 0
    best_model_name = None
    best_pipeline = None
    best_metrics = {}
    
    # Evaluate models
    for name, model in models.items():
        clf_pipeline = Pipeline(steps=[
            ('preprocessor', preprocessor),
            ('classifier', model)
        ])
        
        # Fit model
        clf_pipeline.fit(X_train, y_train)
        
        # Predict
        y_pred = clf_pipeline.predict(X_test)
        y_proba = clf_pipeline.predict_proba(X_test)[:, 1]
        
        # Calculate metrics
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred)
        rec = recall_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred)
        auc = roc_auc_score(y_test, y_proba)
        
        print(f"\n{name} Performance:")
        print(f"  Accuracy:  {acc:.4f}")
        print(f"  Precision: {prec:.4f}")
        print(f"  Recall:    {rec:.4f}")
        print(f"  F1 Score:  {f1:.4f}")
        print(f"  ROC AUC:   {auc:.4f}")
        
        if f1 > best_f1:
            best_f1 = f1
            best_model_name = name
            best_pipeline = clf_pipeline
            best_metrics = {
                'model_name': name,
                'accuracy': round(acc, 4),
                'precision': round(prec, 4),
                'recall': round(rec, 4),
                'f1_score': round(f1, 4),
                'roc_auc': round(auc, 4)
            }
            
    print(f"\nSelecting best model: {best_model_name}")
    
    # Save the best model pipeline
    os.makedirs(BASE_DIR, exist_ok=True)
    joblib.dump(best_pipeline, MODEL_SAVE_PATH)
    print(f"Best model pipeline saved to {MODEL_SAVE_PATH}")
    
    # Extract Feature Importances if available (for Random Forest / Gradient Boosting)
    feature_importances = []
    if best_model_name in ['Random Forest', 'Gradient Boosting']:
        classifier = best_pipeline.named_steps['classifier']
        transformer = best_pipeline.named_steps['preprocessor']
        
        # Get feature names from encoders
        cat_encoder = transformer.named_transformers_['cat'].named_steps['onehot']
        cat_features = cat_encoder.get_feature_names_out(cat_cols)
        all_feature_names = num_cols + list(cat_features)
        
        importances = classifier.feature_importances_
        
        # Clean feature names for visualization
        clean_names = []
        for name in all_feature_names:
            found = False
            for col in cat_cols:
                prefix = col + "_"
                if name.startswith(prefix):
                    val = name[len(prefix):]
                    col_display = col.replace('_', ' ')
                    clean_names.append(f"{col_display}: {val}")
                    found = True
                    break
            if not found:
                col_display = name.replace('_', ' ')
                clean_names.append(col_display)
                
        feat_imp_dict = dict(zip(clean_names, importances))
        # Sort features by importance descending
        sorted_imp = sorted(feat_imp_dict.items(), key=lambda item: item[1], reverse=True)
        feature_importances = [{'feature': k, 'importance': round(float(v), 4)} for k, v in sorted_imp]
    else:
        # For Logistic Regression, we can use absolute coefficients as importance
        classifier = best_pipeline.named_steps['classifier']
        transformer = best_pipeline.named_steps['preprocessor']
        cat_encoder = transformer.named_transformers_['cat'].named_steps['onehot']
        cat_features = cat_encoder.get_feature_names_out(cat_cols)
        all_feature_names = num_cols + list(cat_features)
        
        coeffs = classifier.coef_[0]
        abs_coeffs = np.abs(coeffs)
        norm_coeffs = abs_coeffs / np.sum(abs_coeffs)
        
        clean_names = []
        for name in all_feature_names:
            found = False
            for col in cat_cols:
                prefix = col + "_"
                if name.startswith(prefix):
                    val = name[len(prefix):]
                    col_display = col.replace('_', ' ')
                    clean_names.append(f"{col_display}: {val}")
                    found = True
                    break
            if not found:
                col_display = name.replace('_', ' ')
                clean_names.append(col_display)
                
        feat_imp_dict = dict(zip(clean_names, norm_coeffs))
        sorted_imp = sorted(feat_imp_dict.items(), key=lambda item: item[1], reverse=True)
        feature_importances = [{'feature': k, 'importance': round(float(v), 4)} for k, v in sorted_imp]
        
    # Write metadata json
    metadata = {
        'performance': best_metrics,
        'feature_importances': feature_importances
    }
    
    with open(METADATA_SAVE_PATH, 'w') as f:
        json.dump(metadata, f, indent=4)
    print(f"Model metadata exported to {METADATA_SAVE_PATH}")

if __name__ == '__main__':
    train_pipeline()

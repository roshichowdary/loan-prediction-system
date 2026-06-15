// Loan Application Form Wizard Controller
document.addEventListener('DOMContentLoaded', () => {
    let currentStep = 1;
    const totalSteps = 3;

    const steps = document.querySelectorAll('.wizard-step-content');
    const stepIndicators = document.querySelectorAll('.step-indicator');
    const prevBtn = document.getElementById('prev-btn');
    const nextBtn = document.getElementById('next-btn');
    const submitBtn = document.getElementById('submit-btn');
    const wizardForm = document.getElementById('loan-application-form');
    const errorAlert = document.getElementById('form-error-alert');

    // Update navigation control buttons
    function updateWizardUI() {
        steps.forEach(step => step.classList.remove('active'));
        stepIndicators.forEach(ind => {
            ind.classList.remove('active');
            ind.classList.remove('completed');
            const stepNum = parseInt(ind.getAttribute('data-step'));
            if (stepNum === currentStep) {
                ind.classList.add('active');
            } else if (stepNum < currentStep) {
                ind.classList.add('completed');
            }
        });

        document.getElementById(`step-${currentStep}`).classList.add('active');

        // Toggle buttons
        if (currentStep === 1) {
            prevBtn.style.display = 'none';
        } else {
            prevBtn.style.display = 'inline-flex';
        }

        if (currentStep === totalSteps) {
            nextBtn.style.display = 'none';
            submitBtn.style.display = 'inline-flex';
        } else {
            nextBtn.style.display = 'inline-flex';
            submitBtn.style.display = 'none';
        }
    }

    // Step Validation checks
    function validateStep(step) {
        errorAlert.style.display = 'none';
        
        if (step === 1) {
            // Dropdowns (Gender, Married, Dependents, Education, Self_Employed)
            const gender = document.getElementById('gender').value;
            const married = document.getElementById('married').value;
            const dependents = document.getElementById('dependents').value;
            const education = document.getElementById('education').value;
            const self_employed = document.getElementById('self_employed').value;

            if (!gender || !married || !dependents || !education || !self_employed) {
                showError("Please fill in all personal information fields.");
                return false;
            }
            return true;
        }

        if (step === 2) {
            // Financial details (ApplicantIncome, CoapplicantIncome, LoanAmount, Loan_Amount_Term)
            const appIncome = parseFloat(document.getElementById('applicant_income').value);
            const coappIncome = parseFloat(document.getElementById('coapplicant_income').value);
            const loanAmt = parseFloat(document.getElementById('loan_amount').value);
            const loanTerm = parseFloat(document.getElementById('loan_amount_term').value);

            if (isNaN(appIncome) || appIncome < 0) {
                showError("Applicant Income must be a valid non-negative number.");
                return false;
            }
            if (isNaN(coappIncome) || coappIncome < 0) {
                showError("Co-applicant Income must be a valid non-negative number.");
                return false;
            }
            if (isNaN(loanAmt) || loanAmt <= 0) {
                showError("Loan Amount must be a valid positive number.");
                return false;
            }
            if (isNaN(loanTerm) || loanTerm <= 0) {
                showError("Loan Term must be a valid positive number.");
                return false;
            }
            return true;
        }

        if (step === 3) {
            const creditHistory = document.getElementById('credit_history').value;
            const propertyArea = document.getElementById('property_area').value;

            if (!creditHistory || !propertyArea) {
                showError("Please complete all credit and location questions.");
                return false;
            }
            return true;
        }

        return true;
    }

    function showError(msg) {
        errorAlert.style.display = 'flex';
        errorAlert.querySelector('.error-message').textContent = msg;
        window.scrollTo({ top: errorAlert.offsetTop - 100, behavior: 'smooth' });
    }

    // Nav Listeners
    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            if (validateStep(currentStep)) {
                currentStep++;
                updateWizardUI();
            }
        });
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            currentStep--;
            updateWizardUI();
        });
    }

    // Submit handler
    if (wizardForm) {
        wizardForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            if (!validateStep(currentStep)) return;

            // Form Submit state
            const submitBtnText = submitBtn.querySelector('.btn-text');
            const originalText = submitBtnText.textContent;
            submitBtnText.textContent = "Calculating Prediction...";
            submitBtn.disabled = true;

            // Gather inputs
            const payload = {
                gender: document.getElementById('gender').value,
                married: document.getElementById('married').value,
                dependents: document.getElementById('dependents').value,
                education: document.getElementById('education').value,
                self_employed: document.getElementById('self_employed').value,
                applicant_income: document.getElementById('applicant_income').value,
                coapplicant_income: document.getElementById('coapplicant_income').value,
                loan_amount: document.getElementById('loan_amount').value,
                loan_amount_term: document.getElementById('loan_amount_term').value,
                credit_history: document.getElementById('credit_history').value,
                property_area: document.getElementById('property_area').value
            };

            try {
                const response = await fetch('/api/predict', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                const result = await response.get_json ? await response.get_json() : await response.json();

                if (!response.ok) {
                    throw new Error(result.error || "Prediction request failed.");
                }

                // Hide form, show result
                document.getElementById('wizard-container').style.display = 'none';
                const resultSection = document.getElementById('result-section');
                resultSection.style.display = 'block';

                const resultCard = resultSection.querySelector('.result-card');
                const badge = document.getElementById('status-badge');
                const desc = document.getElementById('status-description');
                const recText = document.getElementById('status-recommendation');
                const downloadReportBtn = document.getElementById('download-report-btn');
                
                // Configure Download Report URL
                if (downloadReportBtn) {
                    downloadReportBtn.href = `/report/${result.application_id}`;
                }

                // Set outcome specifics
                if (result.prediction === 'Y') {
                    resultCard.className = "card result-card approved";
                    badge.className = "result-badge";
                    badge.textContent = "Approved";
                    desc.innerHTML = `Congratulations! Our Machine Learning system has evaluated your application and predicted a <strong>High Likelihood</strong> of loan approval.`;
                    recText.textContent = "Your details fulfill the key credit score requirements. You can download the generated report below for official review.";
                } else {
                    resultCard.className = "card result-card rejected";
                    badge.className = "result-badge";
                    badge.textContent = "Rejected";
                    desc.innerHTML = `Unfortunately, our Machine Learning system has predicted that this application is <strong>Likely to be Rejected</strong>.`;
                    
                    if (parseFloat(payload.credit_history) === 0.0) {
                        recText.textContent = "The primary indicator for this prediction is 'Insufficient Credit History'. Banking risk models strongly penalize scores of 0.0.";
                    } else {
                        recText.textContent = "Risk indicators suggest the requested loan amount might be excessive compared to the total monthly income indexes.";
                    }
                }

                // Animate SVG Gauge
                animateGauge(result.probability);

            } catch (err) {
                showError(err.message || "An unexpected error occurred during inference.");
            } finally {
                submitBtnText.textContent = originalText;
                submitBtn.disabled = false;
            }
        });
    }

    // Animate Circular SVG progress ring
    function animateGauge(probability) {
        const circle = document.getElementById('gauge-circle');
        if (!circle) return;

        const radius = circle.r.baseVal.value;
        const circumference = radius * 2 * Math.PI;

        circle.style.strokeDasharray = `${circumference} ${circumference}`;
        circle.style.strokeDashoffset = circumference;

        // Set colour depending on approval probability threshold
        if (probability >= 0.5) {
            circle.style.stroke = 'var(--success)';
        } else {
            circle.style.stroke = 'var(--danger)';
        }

        // Animate stroke offset
        const offset = circumference - (probability * circumference);
        
        setTimeout(() => {
            circle.style.transition = 'stroke-dashoffset 1.5s ease-out-in';
            circle.style.strokeDashoffset = offset;
        }, 100);

        // Animate count number
        const textVal = document.getElementById('gauge-text');
        let currentProb = 0;
        const targetProb = Math.round(probability * 100);
        const timer = setInterval(() => {
            if (currentProb >= targetProb) {
                clearInterval(timer);
                textVal.textContent = `${targetProb}%`;
            } else {
                currentProb++;
                textVal.textContent = `${currentProb}%`;
            }
        }, 12);
    }

    // Initialize UI
    if (steps.length > 0) {
        updateWizardUI();
    }
});

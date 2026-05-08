# 🛡️ KYC Customer Verification & Data Validation System

> A production-style KYC compliance dashboard simulating the real workflow of a KYC / AML Analyst in banking and fintech.

---

## 📸 Screenshots

| Login Page | Dashboard | Risk Monitor |
|-----------|-----------|-------------|
| *(screenshot)* | *(screenshot)* | *(screenshot)* |

---

## 🚀 Features

| Feature | Details |
|--------|---------|
| 🔐 Analyst Login | Role-based access with session management |
| 📁 CSV/Excel Upload | Batch process hundreds of records at once |
| ✅ Field Validation | PAN, Aadhaar, Email, Mobile, Name, DOB |
| 📊 Analytics Dashboard | Live KPIs + 3 interactive charts |
| 🔴 Risk Engine | Weighted scoring → Low / Medium / High |
| ⚠️ Suspicious Activity | Multi-flag detection with audit trail |
| 🔍 Customer Search | Lookup by PAN, Customer ID, or Name |
| 📝 Manual Entry | Single-record on-the-fly verification |
| 📥 Report Export | Formatted Excel (.xlsx) + CSV download |

---

## 🗂️ Project Structure

```
kyc_system/
│
├── main.py               # Streamlit app — UI, routing, charts
├── validation.py         # Field-level validators (PAN, Aadhaar, etc.)
├── risk_analysis.py      # Risk scoring engine
├── report_generator.py   # Excel report builder (openpyxl)
├── sample_data.csv       # 20 demo customer records
├── requirements.txt      # Python dependencies
└── README.md             # This file
```

---

## ⚙️ Setup Guide

### 1. Prerequisites
- Python 3.9 or higher
- pip (Python package manager)

### 2. Clone / Download the project
```bash
# If using git
git clone https://github.com/ashishkumar0407/Streamlit
cd kyc-system

# Or just unzip the downloaded folder
cd kyc_system
```

### 3. Create a virtual environment (recommended)
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Run the application
```bash
streamlit run main.py
```

The app will open at **http://localhost:8501**

### 6. Login credentials

| Username | Password | Role |
|----------|----------|------|
| `demo`   | `demo`   | Demo Analyst |
| `analyst`| `kyc2024`| KYC Analyst |
| `admin`  | `admin123`| Admin |

---

## 📋 Validation Rules

### PAN Number
- Format: 5 letters + 4 digits + 1 letter (`ABCDE1234F`)
- Example valid: `RAJPK5678L`

### Aadhaar Number
- Exactly 12 digits
- Cannot start with 0 or 1
- Example valid: `234567890123`

### Mobile Number
- Exactly 10 digits
- Must start with 6, 7, 8, or 9 (Indian numbers)

### Email
- Standard email format with valid domain

### Date of Birth
- Format: YYYY-MM-DD
- Customer must be ≥ 18 years old

---

## 🔴 Risk Scoring Logic

| Factor | Score Added |
|--------|------------|
| Invalid PAN | +30 |
| Invalid Aadhaar | +30 |
| Duplicate account (PAN/Aadhaar) | +35 |
| Transaction > ₹10 Lakh | +25 |
| Transaction > 5× annual income | +25 |
| Missing mandatory documents | +20 |
| Invalid name / DOB | +15 each |
| Invalid email / mobile | +10 each |

**Tiers:**
- 🟢 **Low Risk**: Score 0–29
- 🟠 **Medium Risk**: Score 30–59
- 🔴 **High Risk**: Score 60+

---

## 📥 Report Output

The Excel report contains **3 sheets**:
1. **Summary** — KPI dashboard with key metrics
2. **Customer Details** — Full records with color-coded risk tiers
3. **High Risk Alerts** — Filtered flagged accounts for escalation

---

## 🔮 Future Improvements

- [ ] PostgreSQL / SQLite database backend for persistent storage
- [ ] REST API (FastAPI) for integration with core banking systems
- [ ] Machine learning risk model (XGBoost) replacing rule-based scoring
- [ ] Real-time Aadhaar UIDAI API integration for live verification
- [ ] NSDL PAN verification API integration
- [ ] PDF report generation (WeasyPrint / ReportLab)
- [ ] Email alerts for high-risk flagged accounts
- [ ] Audit log with timestamped analyst actions
- [ ] Multi-language support (Hindi, Tamil, etc.)
- [ ] Docker containerization for deployment
- [ ] Role-based access control (Admin / Analyst / Viewer)

---

## 💼 Resume Description

> **KYC Customer Verification & Compliance Dashboard** | Python, Streamlit, Pandas  
> Built a full-stack compliance analytics system simulating KYC analyst workflows. Implemented automated PAN/Aadhaar validation, risk scoring engine (Low/Medium/High), suspicious activity detection, and formatted Excel report generation. Dashboard supports batch CSV processing of 1000+ records with real-time chart analytics.

---

## 📄 License

MIT License — free to use, modify, and distribute for educational and professional purposes.

---

*Built with ❤️ for KYC Analysts, AML Analysts, Data Analysts & Compliance Professionals*

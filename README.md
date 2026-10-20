# GlucoTwin AI

**An AI-powered glucose forecasting and digital-twin research platform**

GlucoTwin AI is a research prototype for exploring short-term continuous glucose monitoring (CGM) forecasting, glucose trajectory simulation, model evaluation, and role-aware access to research data.

The platform combines a React dashboard, a FastAPI backend, pretrained LightGBM forecasting models, a digital-twin simulator, and a separate Streamlit fallback interface.

> **Research-use disclaimer:** GlucoTwin AI is not clinically validated and is not a medical device. Forecasts and simulations are experimental and must not be used to diagnose, treat, or make medical decisions about diabetes. Do not use this project as a substitute for professional medical advice.

---

## Features

- **Forecasting:** Pretrained LightGBM models for 60-minute and 120-minute glucose forecasts.
- **Digital Twin Explorer:** Explore authorized CGM records and glucose trajectories.
- **Simulation Laboratory:** Step through simulations using model inference.
- **Model Intelligence Lab:** Inspect model capabilities and evaluation results.
- **Secure Research Workspace:** Explore role-aware access controls and security auditing.
- **Authentication and authorization:** FastAPI authentication with password hashing, JWT access tokens, and role-based access controls.
- **Research evaluation:** Patient-grouped cross-validation and exploratory external evaluation.
- **Streamlit fallback:** A separate interface retained for administrative and research workflows.

---

## Architecture

``````
React + TypeScript Dashboard
        |
   HTTP / JSON + JWT
        v
  FastAPI Backend
        |
  +-----+-----+-----+
  |           |     |
Auth     Forecast  Data &
& RBAC   & Sim     Eval
        |
  Pretrained LightGBM models
  Authorized research data
  SQLite application database

Separate Streamlit fallback interface
``````

---

## Technology Stack

| Component            | Technology                                        |
|----------------------|---------------------------------------------------|
| Frontend             | React 19, TypeScript, Vite, Tailwind CSS          |
| Backend API          | Python, FastAPI, Uvicorn                          |
| Forecasting          | LightGBM, joblib                                  |
| Application database | SQLite                                            |
| Authentication       | Password hashing, JWT, role-based access controls |
| Fallback interface   | Streamlit                                         |
| Testing              | pytest                                            |

---

## Project Structure

``````
GlucoTwin-AI/
├── api/                  # FastAPI endpoints and services
├── app/                  # Streamlit interfaces
├── docs/                 # Architecture, setup, and security guides
├── frontend-template/    # React dashboard application
├── models/               # Pretrained forecasting models
├── scripts/              # Evaluation, audit, and utility scripts
├── src/
│   ├── data/             # Data preparation and access
│   ├── database/         # Database schema and repository
│   ├── eval/             # Evaluation utilities
│   ├── models/           # Forecasting and training workflows
│   ├── security/         # Authentication and security services
│   └── twin/             # Digital-twin simulation
├── tests/                # API, security, database, and model tests
├── .env.example          # Example environment configuration
└── model_capabilities.yaml  # Model capability metadata
``````

---

## Getting Started on Windows

### Prerequisites

- Windows 10 or 11
- Python and the project's virtual environment
- Node.js and npm
- Git

The existing development environment has been tested with Python 3.14.4. Compatibility with other Python versions depends on the installed dependencies.

### 1. Open the Project

Open PowerShell and run:

```powershell
cd C:\GlucoTwin-AI
```

If the existing virtual environment is available, activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Configure the API Secret

Set `GLUCOTWIN_JWT_SECRET` to a securely generated random value of at least 32 characters. Keep the value private and never commit it to Git.

The application also supports configuration for token expiration, database location, model directory, and CORS origins. See `.env.example` and `api/config.py` for the actual configuration names and requirements.

Ensure the required dependencies are installed in the virtual environment before starting the services.

### 3. Start the FastAPI Backend

From the project root:

```powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Local endpoints:

- Health check: http://127.0.0.1:8000/api/health
- Interactive API documentation: http://127.0.0.1:8000/docs

Keep this terminal running.

### 4. Start the React Dashboard

Open a second PowerShell terminal:

```powershell
cd C:\GlucoTwin-AI\frontend-template
npm install
npm run dev
```

Open the local URL reported by Vite, normally http://localhost:5173.

### 5. Run the Streamlit Fallback

In another terminal, from the project root:

```powershell
cd C:\GlucoTwin-AI
.\.venv\Scripts\streamlit.exe run app\secure_main.py
```

The local interface normally opens at http://localhost:8501.

### 6. Run the Tests

From the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

Use the test results from your current checkout as the source of truth; previous successful test runs do not guarantee that later changes remain error-free.

For more detailed instructions, see:

- [docs/setup_windows.md](docs/setup_windows.md)
- [docs/dev_startup_windows.md](docs/dev_startup_windows.md)
- [docs/architecture.md](docs/architecture.md)
- [docs/security.md](docs/security.md)

---

## Model Evaluation

The project includes patient-grouped cross-validation on the Shanghai T2DM dataset and an exploratory external evaluation using D1NAMO data.

### Patient-Grouped Cross-Validation

| Forecast Horizon | GlucoTwin MAE | Persistence MAE | GlucoTwin RMSE | Persistence RMSE |
|------------------|---------------|-----------------|----------------|------------------|
| 60 minutes       | 17.911 mg/dL  | 20.166 mg/dL    | 25.546 mg/dL   | 29.388 mg/dL     |
| 120 minutes      | 27.600 mg/dL  | 31.244 mg/dL    | 37.588 mg/dL   | 43.970 mg/dL     |

These figures are from the reported five-fold patient-grouped evaluation. All five folds reportedly outperformed the persistence baseline.

### Exploratory External Evaluation

| Forecast Horizon | GlucoTwin MAE | Persistence MAE | GlucoTwin RMSE | Persistence RMSE |
|------------------|---------------|-----------------|----------------|------------------|
| 60 minutes       | 29.520 mg/dL  | 33.368 mg/dL    | 41.830 mg/dL   | 47.151 mg/dL     |
| 120 minutes      | 46.941 mg/dL  | 51.801 mg/dL    | 63.551 mg/dL   | 70.610 mg/dL     |

The external evaluation involved only nine independent participants. It is exploratory and does not establish clinical validity or generalization to the wider diabetes population.

**Interpretation cautions:**

- Overlapping forecast windows are not statistically independent observations.
- Performance depends on the dataset, preprocessing, evaluation protocol, and forecast horizon.
- Diet-log fields represent logging indicators, not quantified carbohydrate intake or meal composition.
- Improvements over a persistence baseline do not establish clinical benefit.
- Results should be independently reproduced before being relied upon.

---

## Data, Privacy, and Security

- Do not commit raw patient datasets, private records, database files, credentials, tokens, or `.env` files.
- Use only datasets you are authorized to access and redistribute.
- Verify dataset licenses and attribution requirements before sharing any dataset-derived artifacts.
- Use synthetic or appropriately de-identified data for demonstrations.
- Restrict the API to trusted local access during development. Do not expose it publicly without a deployment-specific security review.
- Configure a strong secret, review CORS settings, and rotate demonstration credentials before sharing a deployment.
- Treat authentication and authorization code as security-sensitive and test it before deployment.

---

## Limitations

GlucoTwin AI is an experimental research project. It has not been established as safe or effective for clinical use, and the reported model results are not a substitute for prospective clinical validation. The application may also require environment-specific configuration before it can run on a fresh machine.

---

## Third-Party Software and Attribution

The frontend incorporates the Shadcn Dashboard template and related open-source dependencies. See `frontend-template/LICENSE` and the relevant upstream notices for license terms and attribution requirements.

Third-party licenses may impose additional conditions on redistribution. Review the licenses of included assets and dependencies before releasing the project.

---

## Contributing

Contributions that improve reproducibility, testing, data provenance, security, accessibility, and documentation are welcome. Please avoid submitting private health data, credentials, or other sensitive information.

---

## License

The frontend template contains an MIT license. The licensing terms for the GlucoTwin AI project as a whole should be explicitly established by the project maintainer before distributing the complete repository under a single license.

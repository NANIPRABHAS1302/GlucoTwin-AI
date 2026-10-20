export interface DatasetProvenance {
  id: string;
  name: string;
  cohort: string;
  institution: string;
  license: string;
  totalParticipants: number;
  totalReadings: number;
  samplingIntervalMinutes: number;
  coveragePeriod: string;
  validationStatus: "VERIFIED" | "BENCHMARK_PROCESSED";
  notes: string;
}

export interface HorizonMetric {
  horizonMinutes: number;
  persistenceMAE: number;
  persistenceRMSE: number;
  modelMAE: number;
  modelRMSE: number;
  maeImprovementPct: number;
  rmseImprovementPct: number;
}

export interface CrossValidationSummary {
  horizonMinutes: number;
  patients: number;
  windows: number;
  cvLightgbmMAE: number;
  cvLightgbmRMSE: number;
  cvPersistenceMAE: number;
  cvPersistenceRMSE: number;
  maeDifference: number;
  maeCI95: [number, number];
  rmseDifference: number;
  rmseCI95: [number, number];
  bootstrapReplicates: number;
}

export interface ExternalEvaluationMetric {
  dataset: string;
  horizonMinutes: number;
  participants: number;
  windows: number;
  modelMAE: number;
  modelRMSE: number;
  persistenceMAE: number;
  persistenceRMSE: number;
  maeDifference: number;
}

export interface AblationStudyRecord {
  featureSet: string;
  horizonMinutes: number;
  baselineMAE: number;
  modelMAE: number;
  maeImprovementPct: number;
  baselineRMSE: number;
  modelRMSE: number;
  rmseImprovementPct: number;
}

export interface PatientCGMRecord {
  patientId: string;
  status: "OK" | "WARNING" | "FLAGGED";
  sourceRows: number;
  validCgmRows: number;
  droppedRows: number;
  medianIntervalMinutes: number;
  gapsOver22Min: number;
  gapsOver60Min: number;
  firstTimestamp: string;
  lastTimestamp: string;
  recentReadings: { timestamp: string; glucose: number; provenance: "HISTORICAL" | "SIMULATED" }[];
}

export interface SystemAuditMetric {
  activeUsers: number;
  authorizedRoles: string[];
  totalForecastsGenerated: number;
  persistenceStore: string;
  activeModelVersions: string[];
  testSuitePassRate: string;
}

export const DATASET_PROVENANCE: DatasetProvenance[] = [
  {
    id: "shanghai-t2dm",
    name: "Shanghai T2DM Dataset",
    cohort: "Type 2 Diabetes Mellitus Outpatients & Inpatients",
    institution: "Shanghai Jiao Tong University Affiliated Sixth People's Hospital",
    license: "Open Access Research License / Non-commercial academic attribution",
    totalParticipants: 109,
    totalReadings: 112462,
    samplingIntervalMinutes: 15,
    coveragePeriod: "2020-11-02 to 2022-01-29",
    validationStatus: "VERIFIED",
    notes: "Continuous Glucose Monitoring (Abbott Freestyle Libre Pro) with 15-minute continuous sampling. Preprocessed via strict timestamp continuity and window cadence validation."
  },
  {
    id: "d1namo",
    name: "D1NAMO Dataset (External Benchmark)",
    cohort: "Type 1 Diabetes Mellitus (Pediatric & Adult Ambulatory)",
    institution: "HES-SO Valais-Wallis & University Hospitals of Geneva",
    license: "Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)",
    totalParticipants: 9,
    totalReadings: 2688,
    samplingIntervalMinutes: 15,
    coveragePeriod: "Ambulatory recording sessions",
    validationStatus: "BENCHMARK_PROCESSED",
    notes: "Dubosson et al., PhysioNet. Resampled from raw heterogeneous cadence (8,055 raw readings) to standard 15-minute intervals. Used for blind zero-shot cross-cohort generalization evaluation under CC BY-SA 4.0."
  }
];

export const PRODUCTION_FORECAST_METRICS: HorizonMetric[] = [
  {
    horizonMinutes: 60,
    persistenceMAE: 21.46,
    persistenceRMSE: 30.49,
    modelMAE: 18.71,
    modelRMSE: 26.45,
    maeImprovementPct: 12.78,
    rmseImprovementPct: 13.23
  },
  {
    horizonMinutes: 120,
    persistenceMAE: 34.19,
    persistenceRMSE: 46.89,
    modelMAE: 29.81,
    modelRMSE: 40.67,
    maeImprovementPct: 12.79,
    rmseImprovementPct: 13.27
  }
];

export const GROUPED_CV_METRICS: CrossValidationSummary[] = [
  {
    horizonMinutes: 60,
    patients: 100,
    windows: 111152,
    cvLightgbmMAE: 17.91,
    cvLightgbmRMSE: 25.55,
    cvPersistenceMAE: 20.17,
    cvPersistenceRMSE: 29.39,
    maeDifference: -2.26,
    maeCI95: [-2.76, -1.75],
    rmseDifference: -3.84,
    rmseCI95: [-4.32, -3.35],
    bootstrapReplicates: 1000
  },
  {
    horizonMinutes: 120,
    patients: 100,
    windows: 110680,
    cvLightgbmMAE: 27.60,
    cvLightgbmRMSE: 37.59,
    cvPersistenceMAE: 31.24,
    cvPersistenceRMSE: 43.97,
    maeDifference: -3.64,
    maeCI95: [-4.45, -2.75],
    rmseDifference: -6.38,
    rmseCI95: [-7.21, -5.51],
    bootstrapReplicates: 1000
  }
];

export const D1NAMO_EVALUATION: ExternalEvaluationMetric[] = [
  {
    dataset: "D1NAMO (Zero-Shot Generalization)",
    horizonMinutes: 60,
    participants: 9,
    windows: 2567,
    modelMAE: 29.52,
    modelRMSE: 41.83,
    persistenceMAE: 33.37,
    persistenceRMSE: 47.15,
    maeDifference: -3.85
  },
  {
    dataset: "D1NAMO (Zero-Shot Generalization)",
    horizonMinutes: 120,
    participants: 9,
    windows: 2523,
    modelMAE: 46.94,
    modelRMSE: 63.55,
    persistenceMAE: 51.80,
    persistenceRMSE: 70.61,
    maeDifference: -4.86
  }
];

export const ABLATION_STUDY: AblationStudyRecord[] = [
  {
    featureSet: "CGM Only (Primary Production)",
    horizonMinutes: 60,
    baselineMAE: 21.46,
    modelMAE: 18.71,
    maeImprovementPct: 12.78,
    baselineRMSE: 30.49,
    modelRMSE: 26.45,
    rmseImprovementPct: 13.23
  },
  {
    featureSet: "CGM + Static Clinical Demographics",
    horizonMinutes: 60,
    baselineMAE: 21.46,
    modelMAE: 19.55,
    maeImprovementPct: 8.88,
    baselineRMSE: 30.49,
    modelRMSE: 27.20,
    rmseImprovementPct: 10.78
  },
  {
    featureSet: "CGM + Static + Meal Diet Logs",
    horizonMinutes: 60,
    baselineMAE: 21.46,
    modelMAE: 19.13,
    maeImprovementPct: 10.84,
    baselineRMSE: 30.49,
    modelRMSE: 26.55,
    rmseImprovementPct: 12.93
  },
  {
    featureSet: "CGM Only (Primary Production)",
    horizonMinutes: 120,
    baselineMAE: 34.19,
    modelMAE: 29.81,
    maeImprovementPct: 12.79,
    baselineRMSE: 46.89,
    modelRMSE: 40.67,
    rmseImprovementPct: 13.27
  },
  {
    featureSet: "CGM + Static Clinical Demographics",
    horizonMinutes: 120,
    baselineMAE: 34.19,
    modelMAE: 31.28,
    maeImprovementPct: 8.50,
    baselineRMSE: 46.89,
    modelRMSE: 41.94,
    rmseImprovementPct: 10.57
  },
  {
    featureSet: "CGM + Static + Meal Diet Logs",
    horizonMinutes: 120,
    baselineMAE: 34.19,
    modelMAE: 30.82,
    maeImprovementPct: 9.84,
    baselineRMSE: 46.89,
    modelRMSE: 41.22,
    rmseImprovementPct: 12.10
  }
];

export const PATIENT_SAMPLE_PROFILES: PatientCGMRecord[] = [
  {
    patientId: "2000",
    status: "OK",
    sourceRows: 1339,
    validCgmRows: 1339,
    droppedRows: 0,
    medianIntervalMinutes: 15.0,
    gapsOver22Min: 0,
    gapsOver60Min: 0,
    firstTimestamp: "2020-12-30 13:54:00",
    lastTimestamp: "2021-01-13 12:24:00",
    recentReadings: [
      { timestamp: "2021-01-13 10:39:00", glucose: 142.2, provenance: "HISTORICAL" },
      { timestamp: "2021-01-13 10:54:00", glucose: 148.5, provenance: "HISTORICAL" },
      { timestamp: "2021-01-13 11:09:00", glucose: 154.0, provenance: "HISTORICAL" },
      { timestamp: "2021-01-13 11:24:00", glucose: 159.3, provenance: "HISTORICAL" },
      { timestamp: "2021-01-13 11:39:00", glucose: 161.8, provenance: "HISTORICAL" },
      { timestamp: "2021-01-13 11:54:00", glucose: 163.4, provenance: "HISTORICAL" },
      { timestamp: "2021-01-13 12:09:00", glucose: 158.2, provenance: "HISTORICAL" },
      { timestamp: "2021-01-13 12:24:00", glucose: 152.6, provenance: "HISTORICAL" }
    ]
  },
  {
    patientId: "2001",
    status: "OK",
    sourceRows: 2534,
    validCgmRows: 2534,
    droppedRows: 0,
    medianIntervalMinutes: 15.0,
    gapsOver22Min: 1,
    gapsOver60Min: 0,
    firstTimestamp: "2020-11-02 09:40:00",
    lastTimestamp: "2020-12-01 07:49:00",
    recentReadings: [
      { timestamp: "2020-12-01 06:04:00", glucose: 118.4, provenance: "HISTORICAL" },
      { timestamp: "2020-12-01 06:19:00", glucose: 122.1, provenance: "HISTORICAL" },
      { timestamp: "2020-12-01 06:34:00", glucose: 126.8, provenance: "HISTORICAL" },
      { timestamp: "2020-12-01 06:49:00", glucose: 131.5, provenance: "HISTORICAL" },
      { timestamp: "2020-12-01 07:04:00", glucose: 135.2, provenance: "HISTORICAL" },
      { timestamp: "2020-12-01 07:19:00", glucose: 138.0, provenance: "HISTORICAL" },
      { timestamp: "2020-12-01 07:34:00", glucose: 136.4, provenance: "HISTORICAL" },
      { timestamp: "2020-12-01 07:49:00", glucose: 132.9, provenance: "HISTORICAL" }
    ]
  },
  {
    patientId: "2002",
    status: "OK",
    sourceRows: 571,
    validCgmRows: 571,
    droppedRows: 0,
    medianIntervalMinutes: 15.0,
    gapsOver22Min: 0,
    gapsOver60Min: 0,
    firstTimestamp: "2021-05-13 16:22:00",
    lastTimestamp: "2021-05-19 14:52:00",
    recentReadings: [
      { timestamp: "2021-05-19 13:07:00", glucose: 178.2, provenance: "HISTORICAL" },
      { timestamp: "2021-05-19 13:22:00", glucose: 182.0, provenance: "HISTORICAL" },
      { timestamp: "2021-05-19 13:37:00", glucose: 185.7, provenance: "HISTORICAL" },
      { timestamp: "2021-05-19 13:52:00", glucose: 184.2, provenance: "HISTORICAL" },
      { timestamp: "2021-05-19 14:07:00", glucose: 180.5, provenance: "HISTORICAL" },
      { timestamp: "2021-05-19 14:22:00", glucose: 174.1, provenance: "HISTORICAL" },
      { timestamp: "2021-05-19 14:37:00", glucose: 169.8, provenance: "HISTORICAL" },
      { timestamp: "2021-05-19 14:52:00", glucose: 165.3, provenance: "HISTORICAL" }
    ]
  }
];

export const SYSTEM_AUDIT_METRICS: SystemAuditMetric = {
  activeUsers: 5,
  authorizedRoles: ["admin", "doctor", "patient", "user"],
  totalForecastsGenerated: 0, // Runtime metric — sourced from /api/health at startup
  persistenceStore: "SQLite (data/glucotwin_auth.db) with WAL mode & foreign keys",
  activeModelVersions: ["glucotwin_lgbm_60m.joblib", "glucotwin_lgbm_120m.joblib"],
  testSuitePassRate: "27 passed / 27 tests (100%)"
};

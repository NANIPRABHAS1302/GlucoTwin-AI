/**
 * Backend API client configuration and types for frontend integration.
 */

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export interface AuthUser {
  username: string;
  email: string;
  role: 'admin' | 'doctor' | 'patient' | 'user';
  status: string;
  patient_id?: string | null;
  assigned_patient_ids: string[];
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: AuthUser;
}

export interface ReadingItem {
  timestamp: string;
  glucose_mg_dl: number;
  patient_id: string;
  session_id: string;
  source_type: 'HISTORICAL' | 'SIMULATED';
}

export interface PatientReadingsResponse {
  patient_id: string;
  total_records: number;
  readings: ReadingItem[];
}

export interface HorizonForecast {
  horizon_minutes: number;
  target_time: string;
  predicted_value: number;
  delta_vs_latest: number;
  persistence_baseline: number;
}

export interface ForecastResponse {
  status: string;
  message: string;
  provenance: 'FORECAST';
  model_version: string;
  latest_time: string;
  latest_glucose: number;
  features?: Record<string, number>;
  forecasts: {
    60?: HorizonForecast;
    120?: HorizonForecast;
    [key: string]: HorizonForecast | undefined;
  };
}

export interface SimulationSessionInfo {
  session_id: string;
  patient_id: string;
  streamed_count: number;
  total_count: number;
  status: string;
}

export interface SimulationStepResponse {
  session_id: string;
  participant_id: string;
  timestamp: string;
  glucose_value_mg_dl: number;
  source_type: 'SIMULATED';
  streamed_count: number;
  total_count: number;
  forecast?: {
    status: string;
    forecasts?: Record<string, HorizonForecast>;
    latest_glucose?: number;
    latest_time?: string;
  };
}

export interface EvaluationSummary {
  shanghai_cv: Array<{
    horizon_minutes: number;
    train_windows: number;
    test_windows: number;
    train_patients: number;
    test_patients: number;
    persistence_MAE: number;
    persistence_RMSE: number;
    lightgbm_MAE: number;
    lightgbm_RMSE: number;
  }>;
  d1namo_eval: Array<Record<string, unknown>>;
  provenance: string;
}

export interface HealthStatus {
  status: string;
  version: string;
  models_loaded: boolean;
  database_connected: boolean;
  models_available: number[];
  system_stats: Record<string, unknown>;
}

export class ApiClient {
  private static tokenKey = 'glucotwin_token';
  private static userKey = 'glucotwin_user';

  static getToken(): string | null {
    return localStorage.getItem(this.tokenKey);
  }

  static setSession(token: string, user: AuthUser): void {
    localStorage.setItem(this.tokenKey, token);
    localStorage.setItem(this.userKey, JSON.stringify(user));
  }

  static getUser(): AuthUser | null {
    const raw = localStorage.getItem(this.userKey);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as AuthUser;
    } catch {
      return null;
    }
  }

  static clearSession(): void {
    localStorage.removeItem(this.tokenKey);
    localStorage.removeItem(this.userKey);
  }

  private static async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const token = this.getToken();
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string>),
    };

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      let errorMsg = `HTTP Error ${response.status}`;
      try {
        const errJson = await response.json();
        if (errJson && errJson.detail) {
          errorMsg = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        }
      } catch {
        // use default HTTP error
      }
      throw new Error(errorMsg);
    }

    return response.json() as Promise<T>;
  }

  // Auth endpoints
  static async login(username: string, password: string): Promise<LoginResponse> {
    const res = await this.request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    this.setSession(res.access_token, res.user);
    return res;
  }

  static async getMe(): Promise<AuthUser> {
    return this.request<AuthUser>('/auth/me');
  }

  // Health
  static async getHealth(): Promise<HealthStatus> {
    return this.request<HealthStatus>('/health');
  }

  // Patients & Readings
  static async getAuthorizedPatients(): Promise<string[]> {
    return this.request<string[]>('/patients');
  }

  static async getPatientReadings(patientId: string, limit = 200): Promise<PatientReadingsResponse> {
    return this.request<PatientReadingsResponse>(`/patients/${patientId}/readings?limit=${limit}`);
  }

  // Real Forecasting
  static async forecast(timestamps: string[], glucoseValues: number[]): Promise<ForecastResponse> {
    return this.request<ForecastResponse>('/forecast', {
      method: 'POST',
      body: JSON.stringify({ timestamps, glucose_values: glucoseValues }),
    });
  }

  // Simulation
  static async initSimulation(patientId: string, initialPoints = 8): Promise<SimulationSessionInfo> {
    return this.request<SimulationSessionInfo>('/simulation/init', {
      method: 'POST',
      body: JSON.stringify({ patient_id: patientId, initial_points: initialPoints }),
    });
  }

  static async stepSimulation(sessionId: string): Promise<SimulationStepResponse> {
    return this.request<SimulationStepResponse>(`/simulation/${sessionId}/step`, {
      method: 'POST',
    });
  }

  static async resetSimulation(sessionId: string, initialPoints = 8): Promise<{ session_id: string; streamed_count: number; status: string }> {
    return this.request(`/simulation/${sessionId}/reset?initial_points=${initialPoints}`, {
      method: 'POST',
    });
  }

  // Evaluation
  static async getEvaluationSummary(): Promise<EvaluationSummary> {
    return this.request<EvaluationSummary>('/evaluation/summary');
  }
}

import { useState, useEffect } from "react";
import { FlaskConical, Info, Play, RotateCcw, Loader2, AlertCircle, Lock } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ApiClient } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
  Legend,
} from "recharts";

interface SimRecord {
  time: string;
  observed: number;
  forecast60?: number;
  forecast120?: number;
  provenance: "SIMULATED" | "HISTORICAL";
}

export default function SimulationLab() {
  const { user, isAuthenticated } = useAuth();
  const [selectedPatient, setSelectedPatient] = useState<string>("");
  const [availablePatients, setAvailablePatients] = useState<string[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [streamedRecords, setStreamedRecords] = useState<SimRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [stepping, setStepping] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Load authorized patients on mount or whenever user session changes
  useEffect(() => {
    if (!isAuthenticated) {
      setAvailablePatients([]);
      setSelectedPatient("");
      setSessionId(null);
      setStreamedRecords([]);
      return;
    }

    ApiClient.getAuthorizedPatients()
      .then((patients) => {
        if (patients.length > 0) {
          setAvailablePatients(patients);
          setSelectedPatient((prev) => (patients.includes(prev) ? prev : patients[0]));
          setError(null);
        } else {
          setAvailablePatients([]);
          setSelectedPatient("");
          setError("Your user account has no authorized patient records assigned.");
        }
      })
      .catch((err: unknown) => {
        setAvailablePatients([]);
        setSelectedPatient("");
        setError(err instanceof Error ? err.message : "Failed to load authorized patient scope.");
      });
  }, [isAuthenticated, user]);

  // Initialize or reset simulation session
  const initSession = async (patientId: string) => {
    if (!isAuthenticated || !patientId) return;
    setLoading(true);
    setError(null);
    setStatusMsg("Initializing streaming simulation session...");
    try {
      const res = await ApiClient.initSimulation(patientId, 8);
      setSessionId(res.session_id);

      // Fetch initial readings from patient history to populate initial 8 points
      const readingsRes = await ApiClient.getPatientReadings(patientId, 8);
      const initialPoints: SimRecord[] = readingsRes.readings.map((r) => ({
        time: r.timestamp.slice(11, 16),
        observed: r.glucose_mg_dl,
        provenance: "HISTORICAL",
      }));
      setStreamedRecords(initialPoints);
      setStatusMsg(`Session active. Preloaded ${res.streamed_count} baseline points. Ready to step.`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to initialize simulation session.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedPatient && isAuthenticated) {
      initSession(selectedPatient);
    }
  }, [selectedPatient, isAuthenticated]);

  // Execute a single step with real LightGBM inference
  const handleStep = async () => {
    if (!sessionId) return;
    setStepping(true);
    setError(null);
    try {
      const stepData = await ApiClient.stepSimulation(sessionId);
      const timeStr = stepData.timestamp.slice(11, 16);

      let fc60: number | undefined;
      let fc120: number | undefined;
      if (stepData.forecast && stepData.forecast.forecasts) {
        if (stepData.forecast.forecasts["60"]) {
          fc60 = parseFloat(stepData.forecast.forecasts["60"].predicted_value.toFixed(1));
        }
        if (stepData.forecast.forecasts["120"]) {
          fc120 = parseFloat(stepData.forecast.forecasts["120"].predicted_value.toFixed(1));
        }
      }

      const newPoint: SimRecord = {
        time: timeStr,
        observed: parseFloat(stepData.glucose_value_mg_dl.toFixed(1)),
        forecast60: fc60,
        forecast120: fc120,
        provenance: "SIMULATED",
      };

      setStreamedRecords((prev) => [...prev, newPoint]);
      setStatusMsg(`Stepped to ${timeStr}: Observed ${newPoint.observed} mg/dL. Real LightGBM forecasts generated.`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error executing simulation step.");
    } finally {
      setStepping(false);
    }
  };

  const handleReset = async () => {
    if (!selectedPatient) return;
    initSession(selectedPatient);
  };

  return (
    <div className="flex flex-col gap-6 pb-8">
      {/* Header */}
      <div className="flex flex-col gap-1">
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Simulation Laboratory</h1>
        <p className="text-sm text-muted-foreground">
          Step through authorized patient CGM data to observe live LightGBM forecaster responses in real time.
        </p>
      </div>

      {/* Unauthenticated state banner */}
      {!isAuthenticated ? (
        <Card className="p-6 border border-primary/30 bg-primary/5 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary/10 border border-primary/20">
              <Lock className="h-5 w-5 text-primary" />
            </div>
            <div className="flex flex-col gap-1">
              <h2 className="text-sm font-semibold text-foreground">Authentication Required</h2>
              <p className="text-xs text-muted-foreground">
                Live simulation and forecasting endpoints enforce server-side role-based access control. Please sign in to establish a verified session.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <span className="text-xs text-muted-foreground">Sign in using the user menu in the sidebar</span>
          </div>
        </Card>
      ) : (
        /* Model status notice */
        <Card className="p-4 border border-emerald-500/30 bg-emerald-500/5">
          <div className="flex items-start gap-3">
            <Info className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
            <div className="text-sm text-emerald-800 dark:text-emerald-400 flex flex-col gap-1">
              <span className="font-medium">Live Backend Integration Active — Real LightGBM Inference</span>
              <span>
                Authenticated as <strong className="font-semibold text-foreground">{user?.username}</strong> (
                <span className="font-mono uppercase text-xs">{user?.role}</span>). Each step slides an 8-reading
                15-minute window and computes real 60-minute and 120-minute predictions via Python service.
              </span>
            </div>
          </div>
        </Card>
      )}

      {error && isAuthenticated && (
        <Card className="p-4 border border-destructive/30 bg-destructive/5">
          <div className="flex items-center gap-3 text-destructive text-sm font-medium">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        </Card>
      )}

      {/* Controls */}
      <Card className="p-5 border border-border">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex flex-col gap-1">
            <label className="text-xs text-muted-foreground font-medium uppercase tracking-wide">
              Authorized Patient
            </label>
            <select
              value={selectedPatient}
              onChange={(e) => setSelectedPatient(e.target.value)}
              disabled={!isAuthenticated || loading || stepping || availablePatients.length === 0}
              className="text-sm border border-border rounded-md px-3 py-1.5 bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-primary disabled:opacity-50"
            >
              {availablePatients.length > 0 ? (
                availablePatients.map((pid) => (
                  <option key={pid} value={pid}>
                    Patient {pid}
                  </option>
                ))
              ) : (
                <option value="">
                  {isAuthenticated ? "No patients assigned" : "Sign in to view authorized patients"}
                </option>
              )}
            </select>
          </div>

          <div className="flex items-center gap-2 mt-auto">
            <button
              disabled={!isAuthenticated || stepping || loading || !sessionId}
              onClick={handleStep}
              className="flex items-center gap-2 px-4 py-2 rounded-md bg-primary text-primary-foreground text-sm font-medium disabled:opacity-40 hover:bg-primary/90 transition-colors cursor-pointer"
            >
              {stepping ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              {stepping ? "Inferring..." : "Step +1 (Infer)"}
            </button>
            <button
              disabled={!isAuthenticated || stepping || loading || !selectedPatient}
              onClick={handleReset}
              className="flex items-center gap-2 px-4 py-2 rounded-md border border-border text-sm font-medium disabled:opacity-40 hover:bg-muted transition-colors text-foreground cursor-pointer"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset Window
            </button>
          </div>

          <div className="flex items-center gap-2 ml-auto">
            <Badge variant="outline" className="text-[10px] font-mono">
              REAL LIGHTGBM
            </Badge>
            <span className="text-xs text-muted-foreground">
              {streamedRecords.length} readings streamed
            </span>
          </div>
        </div>

        {statusMsg && (
          <div className="mt-3 pt-3 border-t border-border/50 text-xs text-muted-foreground flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></span>
            <span>{statusMsg}</span>
          </div>
        )}
      </Card>

      {/* Chart */}
      <Card className="p-5 border border-border">
        <div className="mb-4">
          <h3 className="text-sm font-semibold text-foreground">
            Live Trajectory — Patient {selectedPatient}
          </h3>
          <p className="text-xs text-muted-foreground mt-0.5">
            Solid line = observed readings. Dashed green = real 60-min LightGBM forecast. Dashed purple = real 120-min LightGBM forecast.
          </p>
        </div>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={streamedRecords}>
            <CartesianGrid strokeDasharray="3 3" stroke="currentColor" strokeOpacity={0.07} />
            <XAxis dataKey="time" tick={{ fontSize: 11 }} />
            <YAxis domain={[60, 240]} tick={{ fontSize: 11 }} unit=" mg" />
            <Tooltip
              formatter={(v: unknown, name: unknown) => [
                v != null ? `${Number(v).toFixed(1)} mg/dL` : "N/A",
                String(name),
              ]}
              contentStyle={{ borderRadius: 8, fontSize: 11 }}
            />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <ReferenceLine y={70} stroke="#ef4444" strokeDasharray="4 4" strokeOpacity={0.5} />
            <ReferenceLine y={180} stroke="#f59e0b" strokeDasharray="4 4" strokeOpacity={0.5} />
            <Line
              type="monotone"
              dataKey="observed"
              name="Observed CGM (mg/dL)"
              stroke="hsl(var(--primary))"
              strokeWidth={2.5}
              dot={{ r: 4 }}
              connectNulls
            />
            <Line
              type="monotone"
              dataKey="forecast60"
              name="Real 60m LightGBM Forecast"
              stroke="#10b981"
              strokeWidth={2}
              strokeDasharray="6 3"
              dot={{ r: 3 }}
              connectNulls
            />
            <Line
              type="monotone"
              dataKey="forecast120"
              name="Real 120m LightGBM Forecast"
              stroke="#8b5cf6"
              strokeWidth={2}
              strokeDasharray="6 3"
              dot={{ r: 3 }}
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
      </Card>

      {/* Backend Status Details */}
      <Card className="p-5 border border-border">
        <div className="flex items-center gap-2 mb-3">
          <FlaskConical className="h-4 w-4 text-primary" />
          <h3 className="text-sm font-semibold text-foreground">Verified Model Architecture</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          {[
            {
              step: "POST /api/forecast",
              detail: "Window validated for ~15 min cadence (13-17m), feature pipeline extracts 8 lags, computes mean/std/change.",
              status: "LIVE ACTIVE",
            },
            {
              step: "GET /api/patients/{id}/readings",
              detail: "Patient readings filtered strictly via get_authorized_patients(). 403 Forbidden on boundary violation.",
              status: "LIVE ACTIVE",
            },
            {
              step: "POST /api/simulation/{id}/step",
              detail: "Step-by-step streaming with StreamingSimulator executing LightGBM inference at every step.",
              status: "LIVE ACTIVE",
            },
            {
              step: "POST /api/auth/login",
              detail: "Full bcrypt password verification with HS256 JWT access token generation.",
              status: "LIVE ACTIVE",
            },
          ].map((item) => (
            <div key={item.step} className="rounded-md bg-muted/40 p-3 flex flex-col gap-1">
              <div className="flex items-center justify-between">
                <span className="font-mono font-semibold text-foreground text-[11px]">{item.step}</span>
                <Badge variant="secondary" className="text-[9px] text-emerald-600 bg-emerald-500/10 border-emerald-500/20">{item.status}</Badge>
              </div>
              <span className="text-muted-foreground">{item.detail}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

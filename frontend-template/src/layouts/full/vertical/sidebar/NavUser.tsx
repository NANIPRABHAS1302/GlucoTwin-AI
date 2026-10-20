import { useState } from "react";
import { UserCircle, LogOut, LogIn, KeyRound } from "lucide-react";
import {
  SidebarMenu,
  SidebarMenuItem,
  SidebarMenuButton,
  SidebarGroupContent,
  SidebarGroup,
} from "@/components/ui/sidebar";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/context/AuthContext";

export function NavUser() {
  const { user, isAuthenticated, logout, login } = useAuth();
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [username, setUsername] = useState("admin_demo");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await login(username, password);
      setShowLoginModal(false);
      setPassword("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <SidebarGroup className="mt-auto p-0">
        <SidebarGroupContent>
          <SidebarMenu>
            <SidebarMenuItem>
              {isAuthenticated && user ? (
                <SidebarMenuButton
                  size="lg"
                  className="h-full cursor-pointer hover:bg-muted/50"
                  onClick={logout}
                  title="Click to sign out"
                >
                  <div className="flex items-center gap-3 w-full">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 border border-primary/20">
                      <UserCircle className="h-4 w-4 text-primary" />
                    </div>
                    <div className="flex flex-col flex-1 text-left text-sm leading-tight hide-menu whitespace-nowrap">
                      <span className="truncate font-semibold text-foreground">{user.username}</span>
                      <div className="flex items-center gap-1.5 mt-0.5">
                        <Badge variant="outline" className="text-[10px] uppercase font-mono px-1 py-0 h-4">
                          {user.role}
                        </Badge>
                        <span className="text-[10px] text-muted-foreground truncate">
                          {user.patient_id ? `P-${user.patient_id}` : "Full Scope"}
                        </span>
                      </div>
                    </div>
                    <LogOut className="h-4 w-4 text-muted-foreground shrink-0 hide-menu hover:text-destructive" />
                  </div>
                </SidebarMenuButton>
              ) : (
                <SidebarMenuButton
                  size="lg"
                  className="h-full cursor-pointer hover:bg-primary/5"
                  onClick={() => setShowLoginModal(true)}
                  title="Sign in with credentials"
                >
                  <div className="flex items-center gap-3 w-full">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-muted border border-border">
                      <KeyRound className="h-4 w-4 text-muted-foreground" />
                    </div>
                    <div className="flex flex-col flex-1 text-left text-sm leading-tight hide-menu whitespace-nowrap">
                      <span className="truncate font-medium text-foreground">Sign In</span>
                      <span className="truncate text-xs text-muted-foreground">Authenticate session</span>
                    </div>
                    <LogIn className="h-4 w-4 text-primary shrink-0 hide-menu" />
                  </div>
                </SidebarMenuButton>
              )}
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroupContent>
      </SidebarGroup>

      {/* Login Modal */}
      {showLoginModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4">
          <div className="bg-card border border-border rounded-xl shadow-2xl max-w-sm w-full p-6 flex flex-col gap-4">
            <div className="flex flex-col gap-1">
              <h2 className="text-lg font-bold text-foreground">Authenticate Session</h2>
              <p className="text-xs text-muted-foreground">
                Enter your registered credentials. Verified server-side via bcrypt.
              </p>
            </div>

            {error && (
              <div className="p-3 text-xs rounded-lg bg-destructive/10 text-destructive border border-destructive/20">
                {error}
              </div>
            )}

            <div className="flex items-center gap-1.5 p-1 bg-muted/60 rounded-lg text-xs">
              <button
                type="button"
                onClick={() => { setUsername("doctor_demo"); setPassword("DoctorDemoPassword123!"); }}
                className="flex-1 py-1 rounded bg-background shadow-xs font-medium text-foreground hover:bg-background/80 cursor-pointer"
              >
                Doctor Demo
              </button>
              <button
                type="button"
                onClick={() => { setUsername("admin_demo"); setPassword("AdminDemoPassword123!"); }}
                className="flex-1 py-1 rounded bg-background shadow-xs font-medium text-foreground hover:bg-background/80 cursor-pointer"
              >
                Admin Demo
              </button>
            </div>

            <form onSubmit={handleLoginSubmit} className="flex flex-col gap-3">
              <div className="flex flex-col gap-1">
                <label className="text-xs font-medium text-muted-foreground">Username</label>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="px-3 py-2 text-sm border border-border rounded-lg bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-primary"
                  required
                />
              </div>

              <div className="flex flex-col gap-1">
                <label className="text-xs font-medium text-muted-foreground">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Password (min 16 chars)"
                  className="px-3 py-2 text-sm border border-border rounded-lg bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-primary"
                  required
                />
              </div>

              <div className="flex items-center justify-end gap-2 mt-2">
                <button
                  type="button"
                  onClick={() => setShowLoginModal(false)}
                  className="px-3 py-1.5 text-xs text-muted-foreground hover:text-foreground border border-border rounded-lg cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-1.5 text-xs font-semibold bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50 cursor-pointer"
                >
                  {loading ? "Verifying..." : "Sign In"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}

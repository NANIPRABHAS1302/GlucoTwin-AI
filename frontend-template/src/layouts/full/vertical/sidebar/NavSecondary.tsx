import { ShieldCheck } from "lucide-react";

export function NavSecondary() {
  return (
    <div className="-mx-4 border-t border-border px-5 py-4">
      <div className="flex items-start gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-primary/10 border border-primary/20">
          <ShieldCheck className="h-4 w-4 text-primary" />
        </div>
        <div className="flex flex-col gap-0.5">
          <span className="text-sm font-medium text-foreground">Research Access</span>
          <span className="text-xs text-muted-foreground">
            All data is de-identified. No PHI transmitted.
          </span>
        </div>
      </div>
    </div>
  );
}

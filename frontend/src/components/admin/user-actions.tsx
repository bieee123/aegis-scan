"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Ban, LogOut, RotateCcw } from "lucide-react";
import { api, apiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const ROLES = ["USER", "ADMIN", "SUPER_ADMIN"];

export function UserActions({
  userId,
  role,
  status,
}: {
  userId: number;
  role: string;
  status: string;
}) {
  const queryClient = useQueryClient();
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["admin-users"] });
    queryClient.invalidateQueries({ queryKey: ["admin-user", String(userId)] });
    queryClient.invalidateQueries({ queryKey: ["admin-audit-logs"] });
  };

  const update = useMutation({
    mutationFn: (patch: { status?: "active" | "suspended"; role?: string }) =>
      api.adminUpdateUser(userId, patch),
    onSuccess: () => {
      setError(null);
      refresh();
    },
    onError: (err) => setError(apiError(err)),
  });

  const forceLogout = useMutation({
    mutationFn: () => api.adminForceLogout(userId),
    onSuccess: () => {
      setError(null);
      refresh();
    },
    onError: (err) => setError(apiError(err)),
  });

  const busy = update.isPending || forceLogout.isPending;

  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-center gap-2">
        <Select
          value={role}
          onValueChange={(v) => v && update.mutate({ role: v })}
          disabled={busy}
        >
          <SelectTrigger className="h-8 text-xs data-[size=default]:h-8">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {ROLES.map((r) => (
              <SelectItem key={r} value={r}>
                {r}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {status === "active" ? (
          <Button
            size="sm"
            variant="outline"
            disabled={busy}
            onClick={() => update.mutate({ status: "suspended" })}
          >
            <Ban className="mr-1.5 h-3.5 w-3.5" /> Suspend
          </Button>
        ) : (
          <Button
            size="sm"
            variant="outline"
            disabled={busy}
            onClick={() => update.mutate({ status: "active" })}
          >
            <RotateCcw className="mr-1.5 h-3.5 w-3.5" /> Reactivate
          </Button>
        )}

        <Button
          size="sm"
          variant="outline"
          disabled={busy}
          onClick={() => forceLogout.mutate()}
        >
          <LogOut className="mr-1.5 h-3.5 w-3.5" /> Force logout
        </Button>
      </div>
      {error && <p className="text-xs text-destructive">{error}</p>}
    </div>
  );
}

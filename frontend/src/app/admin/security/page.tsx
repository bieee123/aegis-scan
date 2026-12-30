"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import {
  AdminPageHeader,
  ErrorNote,
  LoadingNote,
} from "@/components/admin/ui";
import { Card, CardContent } from "@/components/ui/card";

export default function AdminSecurityPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["admin-security-abuse"],
    queryFn: () => api.adminSecurityAbuse(),
  });

  if (isLoading) return <LoadingNote />;
  if (error) return <ErrorNote error={error} />;

  return (
    <>
      <AdminPageHeader
        title="Abuse & rate-limit monitoring"
        subtitle="Top rate-limited actors, suspicious repeated scans, and SSRF attempts."
      />

      <Card>
        <CardContent className="space-y-2 p-4 text-sm">
          <p className="font-medium text-foreground">Abuse signals</p>
          <p className="text-muted-foreground">
            {data?.reason ||
              "Not available yet — abuse and SSRF event logging is not persisted."}
          </p>
        </CardContent>
      </Card>
    </>
  );
}

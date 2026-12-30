"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import {
  AdminPageHeader,
  ErrorNote,
  LoadingNote,
} from "@/components/admin/ui";
import { Card, CardContent } from "@/components/ui/card";

export default function AdminSchedulesPage() {
  const schedules = useQuery({
    queryKey: ["admin-schedules"],
    queryFn: () => api.adminSchedules(),
  });
  const notifications = useQuery({
    queryKey: ["admin-notifications"],
    queryFn: () => api.adminNotifications(),
  });

  if (schedules.isLoading || notifications.isLoading) return <LoadingNote />;
  if (schedules.error) return <ErrorNote error={schedules.error} />;
  if (notifications.error) return <ErrorNote error={notifications.error} />;

  return (
    <>
      <AdminPageHeader
        title="Schedules & notifications"
        subtitle="Scheduled scan monitoring and notification delivery logs."
      />

      <Card>
        <CardContent className="space-y-2 p-4 text-sm">
          <p className="font-medium text-foreground">Scheduled scans</p>
          <p className="text-muted-foreground">
            {schedules.data?.reason ||
              "Not available yet — scheduled scans arrive with v1.2.0."}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="space-y-2 p-4 text-sm">
          <p className="font-medium text-foreground">Notification deliveries</p>
          <p className="text-muted-foreground">
            {notifications.data?.reason ||
              "Not available yet — notification channels arrive with v1.2.0."}
          </p>
        </CardContent>
      </Card>
    </>
  );
}

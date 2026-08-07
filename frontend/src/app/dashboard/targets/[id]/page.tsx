import { TargetDetail } from "@/components/dashboard/target-detail";

export default async function TargetDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <TargetDetail targetId={id} />;
}

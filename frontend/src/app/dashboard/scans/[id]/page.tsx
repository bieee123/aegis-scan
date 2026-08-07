import { ScanDetail } from "@/components/dashboard/scan-detail";

export default async function ScanDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <ScanDetail scanId={id} />;
}

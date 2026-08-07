import { FindingDetail } from "@/components/dashboard/finding-detail";

export default async function FindingDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ scan?: string }>;
}) {
  const [{ id }, { scan }] = await Promise.all([params, searchParams]);
  return <FindingDetail findingId={id} scanId={scan} />;
}

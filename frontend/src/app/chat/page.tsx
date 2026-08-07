"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { ScanChat } from "@/components/chat/scan-chat";
import { useIsAuthed } from "@/lib/use-auth";

function ChatPageInner() {
  const authed = useIsAuthed();
  const params = useSearchParams();
  const scan = params.get("scan");
  const url = params.get("url");
  const initialScanId = scan ? Number(scan) : undefined;

  return (
    <ScanChat
      initialScanId={Number.isFinite(initialScanId) ? initialScanId : undefined}
      presetUrl={url ?? undefined}
      authed={authed}
    />
  );
}

export default function ChatPage() {
  return (
    <Suspense fallback={null}>
      <ChatPageInner />
    </Suspense>
  );
}

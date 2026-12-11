import type { Metadata } from "next";
import { LegalPage } from "@/components/shared/LegalPage";

export const metadata: Metadata = {
  title: "Privacy | CoverageKeeper",
  description: "What CoverageKeeper keeps, what it sends and where.",
};

export default function PrivacyPage() {
  return <LegalPage kind="privacy" />;
}

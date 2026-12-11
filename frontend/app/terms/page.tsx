import type { Metadata } from "next";
import { LegalPage } from "@/components/shared/LegalPage";

export const metadata: Metadata = {
  title: "Terms of use | CoverageKeeper",
  description: "Plain-language terms for using CoverageKeeper, a prototype for learning.",
};

export default function TermsPage() {
  return <LegalPage kind="terms" />;
}

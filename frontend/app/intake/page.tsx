import type { Metadata } from "next";
import { IntakeApp } from "@/components/IntakeApp";

export const metadata: Metadata = {
  title: "CoverageKeeper intake",
  robots: { index: false, follow: false },
};

export default function IntakePage() {
  return <IntakeApp />;
}

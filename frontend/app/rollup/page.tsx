import type { Metadata } from "next";
import { RollupApp } from "@/components/results/RollupApp";

export const metadata: Metadata = { title: "Hours and income calculator | CoverageKeeper" };

export default function RollupPage() {
  return <RollupApp />;
}

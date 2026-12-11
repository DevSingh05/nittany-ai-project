import type { Metadata } from "next";
import { AboutPage } from "@/components/shared/AboutPage";

export const metadata: Metadata = {
  title: "About the project | CoverageKeeper",
  description: "What CoverageKeeper is, the rules and sources behind it, and how the SNAP estimate was made.",
};

export default function About() {
  return <AboutPage />;
}

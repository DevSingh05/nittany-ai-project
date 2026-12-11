import type { Metadata } from "next";
import { IntakePoster } from "@/components/intake/IntakePoster";

export const metadata: Metadata = {
  title: "CoverageKeeper intake poster",
  robots: { index: false, follow: false },
};

export default function PosterPage() {
  return (
    <main id="main" className="flex-1">
      <IntakePoster />
    </main>
  );
}

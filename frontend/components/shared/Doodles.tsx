import type { ReactNode } from "react";

// Small hand-drawn style doodles: thin rounded strokes, slightly uneven paths.
// They are decorative (the words next to them carry the meaning), so they are hidden from screen readers.
// Each stroke draws in once and the whole drawing bobs gently. Both stop under prefers-reduced-motion.

function Doodle({ children, className = "size-24", float = true }: { children: ReactNode; className?: string; float?: boolean }) {
  return (
    <svg
      aria-hidden
      focusable="false"
      viewBox="0 0 96 96"
      className={`doodle shrink-0 ${float ? "animate-bob motion-reduce:animate-none" : ""} ${className}`}
    >
      {children}
    </svg>
  );
}

const D = ({ d, delay = 0 }: { d: string; delay?: number }) => (
  <path d={d} pathLength={1} className="doodle-draw" style={{ animationDelay: `${delay}ms` }} />
);

/** A letter peeking out of an envelope. */
export function LetterDoodle({ className }: { className?: string }) {
  return (
    <Doodle className={className}>
      <D d="M10 32 C10 30 12 28 14 28 L82 27 C84 27 86 29 86 31 L87 67 C87 69 85 71 83 71 L13 72 C11 72 9 70 9 68 Z" />
      <D d="M11 31 C28 46 38 52 48 52 C58 52 70 45 85 30" delay={200} />
      <D d="M22 28 L23 16 C23 15 24 14 25 14 L70 13 C71 13 72 14 72 15 L73 27" delay={400} />
      <D d="M31 21 L56 20.5" delay={600} />
      <D d="M31 25 L47 24.6" delay={700} />
    </Doodle>
  );
}

/** A wall calendar with one circled day. */
export function CalendarDoodle({ className }: { className?: string }) {
  return (
    <Doodle className={className}>
      <D d="M14 24 C14 22 16 20 18 20 L78 19 C80 19 82 21 82 23 L83 75 C83 78 81 80 78 80 L18 81 C15 81 13 79 13 76 Z" />
      <D d="M13 38 L83 37" delay={200} />
      <D d="M30 13 L30 26" delay={300} />
      <D d="M66 13 L66 25" delay={350} />
      <D d="M52 54 C58 51 66 55 65 62 C64 69 55 70 50 66 C46 62 47 56 52 54" delay={500} />
      <D d="M24 52 L29 52 M24 62 L29 62 M36 52 L41 52 M36 62 L41 62 M24 72 L29 72 M36 72 L41 72" delay={700} />
    </Doodle>
  );
}

/** A stethoscope, for care and health exemptions. */
export function StethoscopeDoodle({ className }: { className?: string }) {
  return (
    <Doodle className={className}>
      <D d="M26 16 C20 16 18 20 18 26 L18 42 C18 54 26 60 36 60 C46 60 54 54 54 42 L54 26 C54 20 52 16 46 16" />
      <D d="M36 60 C36 76 44 84 58 84 C70 84 76 76 76 66" delay={300} />
      <D d="M76 58 C80 58 83 60 83 64 C83 68 80 71 76 71 C72 71 69 68 69 64 C69 60 72 58 76 58" delay={600} />
      <D d="M26 16 L26 11 M46 16 L46 11" delay={800} />
    </Doodle>
  );
}

/** A hand-drawn circle with a check mark, like a stamp of approval. */
export function StampDoodle({ className, float = true }: { className?: string; float?: boolean }) {
  return (
    <Doodle className={className} float={float}>
      <D d="M48 12 C70 11 85 27 84 48 C83 70 66 85 46 84 C26 83 11 67 12 47 C13 28 28 13 48 12" />
      <D d="M30 49 L43 62 L67 33" delay={500} />
      <D d="M20 20 C16 24 14 28 13 33" delay={900} />
    </Doodle>
  );
}

/** A question mark in a loose circle, for "we need more information". */
export function QuestionDoodle({ className }: { className?: string }) {
  return (
    <Doodle className={className}>
      <D d="M48 12 C70 11 85 27 84 48 C83 70 66 85 46 84 C26 83 11 67 12 47 C13 28 28 13 48 12" />
      <D d="M38 38 C38 30 44 26 49 26 C55 26 60 30 60 36 C60 44 50 45 49 54" delay={500} />
      <D d="M49 64 L49 65" delay={900} />
    </Doodle>
  );
}

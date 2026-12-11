// Public figures we show in the interface. Each one comes from a row in docs/product/facts.md
// and carries its source. Do not add a number here that is not in that table.
import type { Lang } from "./types";

export interface Figure {
  /** Row in docs/product/facts.md. */
  id: string;
  value: Record<Lang, string>;
  label: Record<Lang, string>;
  source: { title: string; url: string };
}

export const FIGURES: Figure[] = [
  {
    id: "F8",
    value: { en: "80 hours", es: "80 horas" },
    label: {
      en: "a month of work, volunteering, job training or school is the Medicaid rule.",
      es: "al mes de trabajo, voluntariado, capacitación o estudio es la regla de Medicaid.",
    },
    source: { title: "PA DHS", url: "https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes" },
  },
  {
    id: "F4",
    value: { en: "About 98,000", es: "Unas 98,000" },
    label: {
      en: "Pennsylvanians no longer get SNAP because of the expanded work rules, by DHS's estimate.",
      es: "personas en Pensilvania ya no reciben SNAP por las nuevas reglas de trabajo, según el cálculo del DHS.",
    },
    source: {
      title: "Capital-Star via PhillyVoice",
      url: "https://www.phillyvoice.com/year-later-one-big-beautiful-bill-act-pennsylvanians-snap/",
    },
  },
  {
    id: "F7",
    value: { en: "59%", es: "59%" },
    label: {
      en: "of college students who may qualify for SNAP did not report getting it (national, 2020).",
      es: "de los universitarios que podrían calificar para SNAP no dijeron recibirlo (nacional, 2020).",
    },
    source: { title: "GAO-24-107074", url: "https://www.gao.gov/products/gao-24-107074" },
  },
];

/** Full enforcement date for the Medicaid work rule (docs/product/facts.md, D7). */
export const ENFORCEMENT_DATE = "2027-07-01";

// Values only a person on the team can supply. Leave a value as an empty string and the UI hides
// the element that would show it. Nothing here is invented, so nothing is shown until it is filled in.
export const SITE = {
  /** Where people can write to the team, for example "team@example.org". */
  contactEmail: "",
  /** The organization or school that runs this deployment. */
  organizationName: "",
  /** The team or course name, if you want it shown in the footer. */
  teamName: "",
  /** Public address of the source code, if you want it linked in the footer. */
  sourceUrl: "",
} as const;

/** Stamp shown in the footer. Both values are set at build time in next.config.ts. */
export const BUILD = {
  version: process.env.NEXT_PUBLIC_APP_VERSION ?? "",
  date: process.env.NEXT_PUBLIC_BUILD_DATE ?? "",
} as const;

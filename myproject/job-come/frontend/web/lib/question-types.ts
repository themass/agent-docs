/** The kinds of interview question the bank files a question under, in one place.
 *
 * The server stores the type as free text, so a type added here needs no migration. The first five
 * are the original ones and keep their ids; "case" and "domain" are for work that is not
 * engineering (a product case, a campaign review, a sales scenario, a design critique). Labels live
 * in the message catalog under `types.*` in the calling namespace. */
export const QUESTION_TYPES: string[] = [
  "behavioral",
  "project_deep",
  "technical",
  "system_design",
  "case",
  "domain",
  "other",
];

export function questionTypeLabel(id: string, t: (key: string) => string): string {
  return QUESTION_TYPES.includes(id) ? t(`types.${id}`) : id;
}

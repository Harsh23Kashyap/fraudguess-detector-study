// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Score { misses: number; rate: number; wilson: [number, number]; cluster_boot: [number, number]; }
export interface ReplicateRow { replicate: number; cell_rep: number; planted: number; [field: string]: number; }
export interface Case {
  id: string; kind: string; size: number; group: number; jitter: number; replicates: number; planted_cards: number;
  claim_ids: string[]; scores: Record<string, Score>; per_replicate: ReplicateRow[];
}
export interface A2Rate { rate: number; cluster_boot_95: [number, number]; }
export interface A2Cell {
  batch: number; jitter: number; kind: string; replicates: number; planted_cards: number;
  rates: Record<string, Record<string, A2Rate>>;
  contrast: Record<string, { difference: number; cluster_boot_95: [number, number]; verdict: string }>;
}
export interface Amendment2 {
  run: string; budgets: string[]; cohort_cards: number; checks: number; corruptions_rejected: number;
  flip: A2Cell[]; jitter: A2Cell[];
  flip_rule: Record<string, { levels: number[]; verdicts: string[]; flip_between: [number, number] }>;
}
export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  run: string;
  claims: { id: string; text: string; display_values: string[] }[];
  primary: { replicates: number; planted_cards: number; iforest_rate: number; mccatch_rate: number; difference: number; cluster_boot_95: [number, number]; margin: number; verdict: string };
  primary_boot10k: [number, number];
  cases: Case[];
  null: Record<string, [number, number, number]>;
  baseline: { n_points: number; n_labelled_1: number; auroc_elki: number; attack_microcluster: { size: number; labelled_1: number } };
  rerun_check: { matched: boolean; n_differences: number };
  amendment2: Amendment2;
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as StudyData;
  if (data.schema !== 1 || !Array.isArray(data.claims) || !Array.isArray(data.cases) || !data.cases.length || !data.amendment2?.flip?.length) throw new Error("unexpected data shape");
  return data;
}

export const DETECTORS: { id: string; name: string }[] = [
  { id: "iforest", name: "Isolation Forest" },
  { id: "mccatch", name: "McCatch" },
  { id: "ecod", name: "ECOD" },
  { id: "iforest_diag", name: "Isolation Forest with diagonal offsets" },
  { id: "region_rule", name: "Region rule (automated analyst)" },
];

export function detectorName(id: string): string {
  return DETECTORS.find((d) => d.id === id)?.name ?? id;
}

export function caseTitle(c: Case): string {
  const shape = c.kind === "MG-$" ? "MG-$, every amount the same" : c.kind === "Small-$" ? "Small-$, small amounts" : "MG-t, one fixed gap";
  const jitter = c.jitter ? `, jitter up to ${c.jitter} s` : "";
  return `${shape}, groups of ${c.group}${jitter}`;
}

export const fmtRate = (x: number): string => x.toFixed(3);
export const fmtCount = (x: number): string => (Number.isInteger(x) ? String(x) : x.toFixed(1));

// "f0.0025" -> "0.25%"; the alert budgets of AMENDMENT-2 as shares of the cohort
export const budgetLabel = (b: string): string => `${+(Number(b.slice(1)) * 100).toFixed(2)}%`;
export const budgetCards = (b: string, cohort: number): number => Math.max(1, Math.round(Number(b.slice(1)) * cohort));
export const shareLabel = (x: number): string => `${+(x * 100).toFixed(1)}%`;

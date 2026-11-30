import type { Defect, PanelAnalysis, Severity } from "./schema";

export type PersistentDefect = {
  before: Defect;
  after: Defect;
  lossDeltaPct: number;
  severityChanged: boolean;
};

export type TimelineDiff = {
  verdict: "improved" | "worsened" | "stable";
  improvedDefectCount: number;
  worseDefectCount: number;
  newDefects: Defect[];
  healedDefects: Defect[];
  persistentDefects: PersistentDefect[];
};

const SEV_RANK: Record<Severity, number> = {
  low: 1,
  medium: 2,
  high: 3,
  critical: 4,
};

export function daysBetween(aMs: number, bMs: number): number {
  return Math.max(0, Math.round(Math.abs(bMs - aMs) / (1000 * 60 * 60 * 24)));
}

export function diffPanels(before: PanelAnalysis, after: PanelAnalysis): TimelineDiff {
  const usedAfter = new Set<number>();
  const healedDefects: Defect[] = [];
  const persistentDefects: PersistentDefect[] = [];

  for (const b of before.defects) {
    const matchIdx = after.defects.findIndex(
      (a, idx) =>
        !usedAfter.has(idx) &&
        a.type.trim().toLowerCase() === b.type.trim().toLowerCase()
    );
    if (matchIdx === -1) {
      healedDefects.push(b);
    } else {
      usedAfter.add(matchIdx);
      const a = after.defects[matchIdx];
      persistentDefects.push({
        before: b,
        after: a,
        lossDeltaPct: a.estimatedEfficiencyLoss - b.estimatedEfficiencyLoss,
        severityChanged: a.severity !== b.severity,
      });
    }
  }

  const newDefects = after.defects.filter((_, idx) => !usedAfter.has(idx));

  let improvedDefectCount = healedDefects.length;
  let worseDefectCount = newDefects.length;

  for (const p of persistentDefects) {
    const sevDelta = SEV_RANK[p.after.severity] - SEV_RANK[p.before.severity];
    if (sevDelta < 0 || p.lossDeltaPct < -0.5) improvedDefectCount++;
    else if (sevDelta > 0 || p.lossDeltaPct > 0.5) worseDefectCount++;
  }

  const condDelta = after.conditionScore - before.conditionScore;
  let verdict: TimelineDiff["verdict"] = "stable";
  if (condDelta >= 3 || improvedDefectCount > worseDefectCount) verdict = "improved";
  else if (condDelta <= -3 || worseDefectCount > improvedDefectCount) verdict = "worsened";

  return {
    verdict,
    improvedDefectCount,
    worseDefectCount,
    newDefects,
    healedDefects,
    persistentDefects,
  };
}

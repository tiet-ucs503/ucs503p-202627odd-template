import type { FullAnalysis } from "./schema";

export const SUGGESTED_PROMPTS: string[] = [
  "Which panel needs attention first and why?",
  "How much energy am I losing to soiling vs. structural defects?",
  "Give me a 7-day maintenance checklist for my technician.",
  "Are any of these defects potential warranty claims?",
];

export function buildSessionContext(session: FullAnalysis): string {
  const { report, panels } = session;
  const panelLines = panels.map(
    (p) =>
      `- ${p.panelId} (${p.fileName}): condition ${p.conditionScore}/100, cleanliness ${p.cleanlinessScore}/100, loss ${p.estimatedTotalEfficiencyLoss}%, defects: ${
        p.defects.map((d) => `${d.type} [${d.severity}, ${d.estimatedEfficiencyLoss}%]`).join("; ") || "none"
      }`
  );
  return [
    `Fleet Health: ${report.fleetHealthScore}/100 | Panels: ${report.panelsAnalyzed} | Avg Loss: ${report.fleetEfficiencyLossPct}%`,
    `Findings: ${report.criticalCount} critical, ${report.highCount} high, ${report.mediumCount} medium, ${report.lowCount} low`,
    `Summary: ${report.executiveSummary}`,
    `Panels:\n${panelLines.join("\n")}`,
  ].join("\n\n");
}

export function CHAT_SYSTEM(sessionContext: string): string {
  return `You are SOLPOP-COPILOT, a senior solar O&M engineer answering questions about a specific photovoltaic inspection session.
Use ONLY the inspection data below. Be concise, practical, and specific with panel IDs and numbers.

${sessionContext}`;
}

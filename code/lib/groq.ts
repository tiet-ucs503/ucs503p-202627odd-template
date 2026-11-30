import Groq from "groq-sdk";
import { MODELS } from "./models";
import { SYNTHESIS_SYSTEM, SYNTHESIS_USER } from "./prompts";
import { SystemReportSchema, type PanelAnalysis, type Severity, type SystemReport } from "./schema";

export type Persona = "engineer" | "junior" | "claims" | "investor";
export type SynthLocale = "en" | "es" | "pt" | "hi" | "fr" | "de" | "zh";

function localFallbackReport(panels: PanelAnalysis[]): SystemReport {
  const n = Math.max(1, panels.length);
  const fleetHealthScore = Math.round(
    panels.reduce((a, p) => a + p.conditionScore, 0) / n
  );
  const fleetEfficiencyLossPct = Number(
    (panels.reduce((a, p) => a + p.estimatedTotalEfficiencyLoss, 0) / n).toFixed(1)
  );
  let criticalCount = 0;
  let highCount = 0;
  let mediumCount = 0;
  let lowCount = 0;
  const allDefects: { panelId: string; type: string; severity: Severity; loss: number; location: string }[] = [];

  for (const p of panels) {
    for (const d of p.defects) {
      if (d.severity === "critical") criticalCount++;
      else if (d.severity === "high") highCount++;
      else if (d.severity === "medium") mediumCount++;
      else lowCount++;
      allDefects.push({
        panelId: p.panelId,
        type: d.type,
        severity: d.severity,
        loss: d.estimatedEfficiencyLoss,
        location: d.location,
      });
    }
  }

  allDefects.sort((a, b) => b.loss - a.loss);
  const topRisks = allDefects.slice(0, 4).map((d) => ({
    risk: `${d.type} (${d.location})`,
    severity: d.severity,
    rationale: `Estimated ${d.loss.toFixed(1)}% efficiency loss detected on ${d.panelId}.`,
    affectedPanelIds: [d.panelId],
  }));

  const recommendations = panels
    .flatMap((p) => p.immediateActions.map((act) => ({ panelId: p.panelId, act, cond: p.conditionScore })))
    .slice(0, 4)
    .map((item, idx) => ({
      title: `Action ${idx + 1} (${item.panelId})`,
      priority: (item.cond < 50 ? "critical" : item.cond < 75 ? "high" : "medium") as Severity,
      timeframe: item.cond < 50 ? "7 days" : "30 days",
      action: item.act,
      expectedImpact: "Recover lost PV generation and prevent further degradation.",
    }));

  return {
    fleetHealthScore,
    panelsAnalyzed: panels.length,
    fleetEfficiencyLossPct,
    estimatedAnnualEnergyLossKwhPerKw: Math.round((fleetEfficiencyLossPct / 100) * 1600),
    nextInspectionInDays: criticalCount > 0 ? 14 : highCount > 0 ? 30 : 90,
    criticalCount,
    highCount,
    mediumCount,
    lowCount,
    maintenanceWindow: criticalCount > 0 ? "Immediate (within 7 days)" : "Next scheduled cycle (30 days)",
    estimatedRevenueAtRisk: fleetEfficiencyLossPct > 10 ? "High" : fleetEfficiencyLossPct > 4 ? "Moderate" : "Low",
    executiveSummary: `Inspected ${panels.length} panel${panels.length === 1 ? "" : "s"} with an average fleet health of ${fleetHealthScore}/100 and ${fleetEfficiencyLossPct}% estimated efficiency loss (local aggregation; add GROQ_API_KEY for AI executive synthesis).`,
    topRisks,
    recommendations,
  };
}

export async function synthesizeReport(
  panels: PanelAnalysis[],
  opts?: { persona?: Persona; locale?: SynthLocale }
): Promise<SystemReport> {
  const apiKey = process.env.GROQ_API_KEY?.trim();
  if (!apiKey) {
    return localFallbackReport(panels);
  }
  const groq = new Groq({ apiKey });
  const persona = opts?.persona ?? "engineer";
  const locale = opts?.locale ?? "en";

  const personaNote =
    persona === "engineer"
      ? "Audience: Senior PV O&M engineer. Use precise technical terminology."
      : persona === "junior"
        ? "Audience: Field technician / homeowner. Use plain, clear, actionable language."
        : persona === "claims"
          ? "Audience: Insurance / warranty claims adjuster. Emphasize root cause, liability, and documentation."
          : "Audience: Asset owner / investor. Emphasize kWh loss, revenue risk, and ROI of remediation.";

  const localeNote =
    locale === "en" ? "Language: English." : `Respond in language code: ${locale}.`;

  const completion = await groq.chat.completions.create({
    model: MODELS.synthesis(),
    temperature: 0.2,
    response_format: { type: "json_object" },
    messages: [
      { role: "system", content: `${SYNTHESIS_SYSTEM}\n\n${personaNote}\n${localeNote}` },
      { role: "user", content: SYNTHESIS_USER(panels) },
    ],
  });

  const content = completion.choices?.[0]?.message?.content;
  if (!content) throw new Error("Empty synthesis response from Groq");

  const parsed = JSON.parse(content);
  return SystemReportSchema.parse(parsed);
}

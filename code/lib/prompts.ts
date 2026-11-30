import type { PanelAnalysis } from "./schema";

export const DETECT_SYSTEM = `You are a computer-vision module detector for photovoltaic (PV) arrays.
Locate individual solar panels in the image and return strict JSON:
{
  "panels": [
    { "bbox": [ymin, xmin, ymax, xmax], "confidence": 0.0-1.0 }
  ]
}
All coordinates must be normalized floats in [0, 1]. If only one close-up panel fills the frame, return 1 or 0 items.`;

export const DETECT_USER = "Detect all distinct solar panels in this image and return their normalized bounding boxes.";

export const VISION_SYSTEM = `You are SOLPOP-VISION, a 20-year senior photovoltaic (PV) inspector.
Inspect the solar panel image against a 21-defect PV taxonomy (microcracks, snail-trails, hotspots, delamination, encapsulant yellowing, PID, soiling, bird-droppings, shading, corrosion, glass breakage, junction-box damage, frame bend, EVA browning, etc.).
Return ONLY valid JSON matching:
{
  "panelId": "PNL-001",
  "fileName": "<fileName>",
  "panelTypeGuess": "Monocrystalline Silicon" | "Polycrystalline Silicon" | "Thin-Film" | string,
  "estimatedCellCount": number,
  "orientation": "landscape" | "portrait",
  "cleanlinessScore": 0-100,
  "conditionScore": 0-100,
  "estimatedTotalEfficiencyLoss": 0-100,
  "confidence": 0-1,
  "imageQuality": "excellent" | "good" | "fair" | "poor",
  "observations": "concise inspector narrative",
  "defects": [
    {
      "type": "string",
      "severity": "low" | "medium" | "high" | "critical",
      "location": "string",
      "confidence": 0-1,
      "estimatedEfficiencyLoss": 0-100,
      "notes": "string",
      "bbox": [ymin, xmin, ymax, xmax] | null
    }
  ],
  "immediateActions": ["string"]
}`;

export const VISION_USER = (fileName: string) =>
  `Inspect this solar panel image (${fileName}) and output the strict JSON inspection report.`;

export const SYNTHESIS_SYSTEM = `You are SOLPOP-ANALYST, a principal solar O&M engineer.
Aggregate the per-panel inspection JSONs into an executive fleet report. Return ONLY valid JSON matching:
{
  "fleetHealthScore": 0-100,
  "panelsAnalyzed": number,
  "fleetEfficiencyLossPct": number,
  "estimatedAnnualEnergyLossKwhPerKw": number,
  "nextInspectionInDays": number,
  "criticalCount": number,
  "highCount": number,
  "mediumCount": number,
  "lowCount": number,
  "maintenanceWindow": "string",
  "estimatedRevenueAtRisk": "string",
  "executiveSummary": "string",
  "topRisks": [
    {
      "risk": "string",
      "severity": "low" | "medium" | "high" | "critical",
      "rationale": "string",
      "affectedPanelIds": ["string"]
    }
  ],
  "recommendations": [
    {
      "title": "string",
      "priority": "low" | "medium" | "high" | "critical",
      "timeframe": "7 days" | "30 days" | "90 days" | string,
      "action": "string",
      "expectedImpact": "string"
    }
  ]
}`;

export const SYNTHESIS_USER = (panelsJsonOrPlaceholder: string | PanelAnalysis[]) =>
  `Synthesize an executive O&M report from these panel inspections:\n${
    typeof panelsJsonOrPlaceholder === "string"
      ? panelsJsonOrPlaceholder
      : JSON.stringify(panelsJsonOrPlaceholder)
  }`;

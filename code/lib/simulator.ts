import type { FullAnalysis, PanelAnalysis, Severity } from "./schema";

export type DefectKey = string;

export function defectKey(panelId: string, index: number): DefectKey {
  return `${panelId}::${index}`;
}

export function presetFixAll(panels: PanelAnalysis[]): Set<DefectKey> {
  const out = new Set<DefectKey>();
  for (const p of panels) {
    for (let i = 0; i < p.defects.length; i++) out.add(defectKey(p.panelId, i));
  }
  return out;
}

export function presetFixSeverity(panels: PanelAnalysis[], severities: Severity[]): Set<DefectKey> {
  const wanted = new Set(severities);
  const out = new Set<DefectKey>();
  for (const p of panels) {
    p.defects.forEach((d, i) => {
      if (wanted.has(d.severity)) out.add(defectKey(p.panelId, i));
    });
  }
  return out;
}

export function presetFixType(panels: PanelAnalysis[], query: string): Set<DefectKey> {
  const q = query.toLowerCase();
  const out = new Set<DefectKey>();
  for (const p of panels) {
    p.defects.forEach((d, i) => {
      if (d.type.toLowerCase().includes(q)) out.add(defectKey(p.panelId, i));
    });
  }
  return out;
}

export function presetFixTopByLoss(panels: PanelAnalysis[], count: number): Set<DefectKey> {
  const all: { key: DefectKey; loss: number }[] = [];
  for (const p of panels) {
    p.defects.forEach((d, i) => {
      all.push({ key: defectKey(p.panelId, i), loss: d.estimatedEfficiencyLoss });
    });
  }
  all.sort((a, b) => b.loss - a.loss);
  return new Set(all.slice(0, count).map((x) => x.key));
}

export type SimulatedPanel = {
  panel: PanelAnalysis;
  baselineConditionScore: number;
  simulatedConditionScore: number;
  baselineEffLossPct: number;
  simulatedEffLossPct: number;
  fixedCount: number;
};

export type SimulationResult = {
  baseline: {
    fleetHealthScore: number;
    fleetEffLossPct: number;
    annualLossKwhPerKw: number;
  };
  simulated: {
    fleetHealthScore: number;
    fleetEffLossPct: number;
    annualLossKwhPerKw: number;
  };
  delta: {
    fixedDefectCount: number;
    fixedPanelCount: number;
    outputRetainedPctDelta: number;
    annualLossDelta: number;
  };
  panels: SimulatedPanel[];
};

const KWH_PER_KW_YEAR = 1600;

export function simulate(session: FullAnalysis, fixed: Set<DefectKey>): SimulationResult {
  let fixedDefectCount = 0;
  let fixedPanelCount = 0;
  const simPanels: SimulatedPanel[] = session.panels.map((p) => {
    let recoveredLoss = 0;
    let panelFixed = 0;
    p.defects.forEach((d, i) => {
      if (fixed.has(defectKey(p.panelId, i))) {
        recoveredLoss += d.estimatedEfficiencyLoss;
        panelFixed++;
      }
    });
    fixedDefectCount += panelFixed;
    if (panelFixed > 0) fixedPanelCount++;
    const baseLoss = p.estimatedTotalEfficiencyLoss;
    const simLoss = Math.max(0, baseLoss - recoveredLoss);
    const totalDefectLoss = p.defects.reduce((a, d) => a + d.estimatedEfficiencyLoss, 0);
    const ratio = totalDefectLoss > 0 ? Math.min(1, recoveredLoss / totalDefectLoss) : 0;
    const baseCond = p.conditionScore;
    const simCond = Math.min(100, Math.round(baseCond + (100 - baseCond) * ratio));

    return {
      panel: p,
      baselineConditionScore: baseCond,
      simulatedConditionScore: simCond,
      baselineEffLossPct: baseLoss,
      simulatedEffLossPct: simLoss,
      fixedCount: panelFixed,
    };
  });

  const n = Math.max(1, simPanels.length);
  const baseHealth = session.report.fleetHealthScore;
  const simHealth = Math.round(
    simPanels.reduce((a, s) => a + s.simulatedConditionScore, 0) / n
  );
  const baseEffLoss = session.report.fleetEfficiencyLossPct;
  const simEffLoss = simPanels.reduce((a, s) => a + s.simulatedEffLossPct, 0) / n;
  const baseAnnual = session.report.estimatedAnnualEnergyLossKwhPerKw;
  const simAnnual = Math.max(0, (simEffLoss / 100) * KWH_PER_KW_YEAR);

  return {
    baseline: {
      fleetHealthScore: baseHealth,
      fleetEffLossPct: baseEffLoss,
      annualLossKwhPerKw: baseAnnual,
    },
    simulated: {
      fleetHealthScore: simHealth,
      fleetEffLossPct: simEffLoss,
      annualLossKwhPerKw: simAnnual,
    },
    delta: {
      fixedDefectCount,
      fixedPanelCount,
      outputRetainedPctDelta: Math.max(0, baseEffLoss - simEffLoss),
      annualLossDelta: simAnnual - baseAnnual,
    },
    panels: simPanels,
  };
}

import { z } from "zod";

export const SeveritySchema = z.enum(["low", "medium", "high", "critical"]);
export type Severity = z.infer<typeof SeveritySchema>;

export const BBoxSchema = z.tuple([z.number(), z.number(), z.number(), z.number()]);
export type BBox = z.infer<typeof BBoxSchema>;

export const ExifMetaSchema = z.object({
  lat: z.number().nullable().optional(),
  lon: z.number().nullable().optional(),
  altitudeM: z.number().nullable().optional(),
  takenAt: z.number().nullable().optional(),
  make: z.string().nullable().optional(),
  model: z.string().nullable().optional(),
});

export const DefectSchema = z.object({
  type: z.string(),
  severity: SeveritySchema,
  location: z.string(),
  confidence: z.number().min(0).max(1),
  estimatedEfficiencyLoss: z.number().min(0).max(100),
  notes: z.string().optional().default(""),
  bbox: BBoxSchema.nullable().optional(),
});
export type Defect = z.infer<typeof DefectSchema>;

export const ImageQualitySchema = z.enum(["excellent", "good", "fair", "poor"]);

export const PanelAnalysisSchema = z.object({
  panelId: z.string(),
  fileName: z.string(),
  panelTypeGuess: z.string(),
  estimatedCellCount: z.number().int().min(0).default(0),
  orientation: z.string().default("landscape"),
  cleanlinessScore: z.number().min(0).max(100),
  conditionScore: z.number().min(0).max(100),
  estimatedTotalEfficiencyLoss: z.number().min(0).max(100),
  confidence: z.number().min(0).max(1),
  imageQuality: ImageQualitySchema,
  observations: z.string(),
  defects: z.array(DefectSchema),
  immediateActions: z.array(z.string()),
  sourceFileName: z.string().optional(),
  sourceIndex: z.number().int().optional(),
  sourceBBox: BBoxSchema.optional(),
  imageDataUrl: z.string().optional(),
  exif: ExifMetaSchema.optional(),
});
export type PanelAnalysis = z.infer<typeof PanelAnalysisSchema>;

export const TopRiskSchema = z.object({
  risk: z.string(),
  severity: SeveritySchema,
  rationale: z.string(),
  affectedPanelIds: z.array(z.string()),
});

export const RecommendationSchema = z.object({
  title: z.string(),
  priority: SeveritySchema,
  timeframe: z.string(),
  action: z.string(),
  expectedImpact: z.string(),
});

export const SystemReportSchema = z.object({
  fleetHealthScore: z.number().min(0).max(100),
  panelsAnalyzed: z.number().int().min(0),
  fleetEfficiencyLossPct: z.number().min(0).max(100),
  estimatedAnnualEnergyLossKwhPerKw: z.number().min(0),
  nextInspectionInDays: z.number().int().min(1),
  criticalCount: z.number().int().min(0),
  highCount: z.number().int().min(0),
  mediumCount: z.number().int().min(0),
  lowCount: z.number().int().min(0),
  maintenanceWindow: z.string(),
  estimatedRevenueAtRisk: z.string(),
  executiveSummary: z.string(),
  topRisks: z.array(TopRiskSchema),
  recommendations: z.array(RecommendationSchema),
});
export type SystemReport = z.infer<typeof SystemReportSchema>;

export const FullAnalysisSchema = z.object({
  panels: z.array(PanelAnalysisSchema),
  report: SystemReportSchema,
  generatedAt: z.string(),
  modelInfo: z.object({
    vision: z.string(),
    synthesis: z.string(),
  }),
});
export type FullAnalysis = z.infer<typeof FullAnalysisSchema>;

import { GoogleGenAI } from "@google/genai";
import { z } from "zod";
import { MODELS } from "./models";
import { DETECT_SYSTEM, DETECT_USER, VISION_SYSTEM, VISION_USER } from "./prompts";
import { BBoxSchema, PanelAnalysisSchema, type BBox, type PanelAnalysis } from "./schema";

export const GATE_SYSTEM = `You are a pre-flight image classifier for a solar panel inspection pipeline.
Determine whether the image shows one or more photovoltaic (PV) solar panels.
Return strict JSON:
{
  "isSolarPanel": boolean,
  "confidence": 0.0-1.0,
  "reason": "short reason",
  "imageDescription": "short description of what is in the image"
}`;

export const GATE_USER = "Is this an image of a solar panel or photovoltaic array?";

export type DetectedPanel = {
  bbox: BBox;
  confidence: number;
};

const GateSchema = z.object({
  isSolarPanel: z.boolean(),
  confidence: z.number().min(0).max(1),
  reason: z.string().default(""),
  imageDescription: z.string().default(""),
});

const DetectResponseSchema = z.object({
  panels: z
    .array(
      z.object({
        bbox: BBoxSchema,
        confidence: z.number().min(0).max(1).default(0.8),
      })
    )
    .default([]),
});

function getClient(): GoogleGenAI {
  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) throw new Error("GEMINI_API_KEY is not configured");
  return new GoogleGenAI({ apiKey });
}

function extractJson(text: string): unknown {
  const trimmed = text.trim();
  try {
    return JSON.parse(trimmed);
  } catch {
    const fenced = trimmed.match(/```(?:json)?\s*([\s\S]*?)```/i);
    if (fenced) return JSON.parse(fenced[1].trim());
    const start = trimmed.indexOf("{");
    const end = trimmed.lastIndexOf("}");
    if (start !== -1 && end > start) {
      return JSON.parse(trimmed.slice(start, end + 1));
    }
    throw new Error("Could not parse JSON from Gemini response");
  }
}

async function generateWithFallback(
  systemInstruction: string,
  userPrompt: string,
  imageBuffer: Buffer,
  mimeType: string
): Promise<{ text: string; model: string }> {
  const ai = getClient();
  const candidates = Array.from(
    new Set([MODELS.visionPrimary(), ...MODELS.visionFallbacks()])
  );
  let lastErr: unknown;

  for (const model of candidates) {
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const res = await ai.models.generateContent({
          model,
          contents: [
            {
              role: "user",
              parts: [
                {
                  inlineData: {
                    mimeType,
                    data: imageBuffer.toString("base64"),
                  },
                },
                { text: userPrompt },
              ],
            },
          ],
          config: {
            systemInstruction,
            responseMimeType: "application/json",
            temperature: 0.2,
          },
        });
        const text = res.text ?? "";
        if (!text) throw new Error(`Empty response from ${model}`);
        return { text, model };
      } catch (e) {
        lastErr = e;
        const msg = e instanceof Error ? e.message : String(e);
        if (attempt === 0 && (msg.includes("503") || msg.includes("UNAVAILABLE"))) {
          await new Promise((r) => setTimeout(r, 1000));
          continue;
        }
        break;
      }
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error(String(lastErr));
}

export async function gatePanelImageWithMeta(buffer: Buffer, mimeType: string) {
  const { text, model } = await generateWithFallback(GATE_SYSTEM, GATE_USER, buffer, mimeType);
  const data = GateSchema.parse(extractJson(text));
  return { data, model };
}

export async function detectPanelsWithMeta(
  buffer: Buffer,
  mimeType: string
): Promise<{ data: DetectedPanel[]; model: string }> {
  const { text, model } = await generateWithFallback(DETECT_SYSTEM, DETECT_USER, buffer, mimeType);
  const parsed = DetectResponseSchema.parse(extractJson(text));
  return { data: parsed.panels, model };
}

export async function analyzePanelImageWithMeta(
  buffer: Buffer,
  mimeType: string,
  fileName: string
): Promise<{ data: PanelAnalysis; model: string }> {
  const { text, model } = await generateWithFallback(
    VISION_SYSTEM,
    VISION_USER(fileName),
    buffer,
    mimeType
  );
  const raw = extractJson(text) as Record<string, unknown>;
  if (!raw.fileName) raw.fileName = fileName;
  if (!raw.panelId) raw.panelId = `PNL-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
  const data = PanelAnalysisSchema.parse(raw);
  return { data, model };
}

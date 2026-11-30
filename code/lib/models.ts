import { createHash } from "node:crypto";

export const MODELS = {
  visionPrimary: () => process.env.GEMINI_MODEL || "gemini-3.5-flash",
  visionFallbacks: () => [
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.8-flash",
  ],
  synthesis: () => process.env.GROQ_MODEL || "llama-3.3-70b-versatile",
};

export function shortHash(input: string): string {
  return createHash("sha256").update(input).digest("hex").slice(0, 12);
}

export function payloadHash(data: unknown): string {
  return createHash("sha256").update(JSON.stringify(data)).digest("hex").slice(0, 16);
}

export type ModelVersionRef = {
  id: string;
  role: string;
  provider: string;
  modelName: string;
  promptHash: string;
};

export function modelVersion(
  role: string,
  provider: string,
  modelName: string,
  ...promptParts: string[]
): ModelVersionRef {
  const promptHash = shortHash(promptParts.join("\n"));
  const id = `mv_${shortHash(`${role}:${provider}:${modelName}:${promptHash}`)}`;
  return { id, role, provider, modelName, promptHash };
}

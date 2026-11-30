import { randomBytes } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import type { FullAnalysis } from "./schema";

export type SharePayload = {
  id: string;
  createdAt: number;
  data: FullAnalysis;
  sourceThumbnails: Record<string, string>;
  label?: string;
};

const SHARE_DIR = path.join(process.cwd(), ".solpop-shares");
const TTL_MS = 30 * 24 * 60 * 60 * 1000;

export function newShareId(): string {
  return randomBytes(6).toString("base64url");
}

function sharePath(id: string): string | null {
  if (!/^[A-Za-z0-9_-]{4,32}$/.test(id)) return null;
  return path.join(SHARE_DIR, `${id}.json`);
}

export async function writeShare(payload: SharePayload): Promise<void> {
  const file = sharePath(payload.id);
  if (!file) throw new Error("Invalid share id");
  await mkdir(SHARE_DIR, { recursive: true });
  await writeFile(file, JSON.stringify(payload), "utf8");
}

export async function readShare(id: string): Promise<SharePayload | null> {
  const file = sharePath(id);
  if (!file) return null;
  try {
    const raw = await readFile(file, "utf8");
    const parsed = JSON.parse(raw) as SharePayload;
    if (Date.now() - parsed.createdAt > TTL_MS) return null;
    return parsed;
  } catch {
    return null;
  }
}

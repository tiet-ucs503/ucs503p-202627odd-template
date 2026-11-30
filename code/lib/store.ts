import { openDB } from "idb";
import type { FullAnalysis } from "./schema";

export type SessionRecord = {
  id: string;
  createdAt: number;
  label: string;
  thumbnail?: string;
  panelCount: number;
  fleetHealthScore: number;
  fleetEfficiencyLossPct: number;
  criticalCount: number;
  highCount: number;
  data: FullAnalysis;
  sourceThumbnails: Record<string, string>;
};

const DB_NAME = "solpop-db";
const DB_VERSION = 1;
const STORE_NAME = "sessions";

async function db() {
  return openDB(DB_NAME, DB_VERSION, {
    upgrade(d) {
      if (!d.objectStoreNames.contains(STORE_NAME)) {
        const s = d.createObjectStore(STORE_NAME, { keyPath: "id" });
        s.createIndex("createdAt", "createdAt");
      }
    },
  });
}

export function newSessionId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `sess_${crypto.randomUUID().slice(0, 12)}`;
  }
  return `sess_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}

export async function saveSession(record: SessionRecord): Promise<void> {
  const d = await db();
  await d.put(STORE_NAME, record);
}

export async function getSession(id: string): Promise<SessionRecord | undefined> {
  const d = await db();
  return d.get(STORE_NAME, id);
}

export async function listSessions(): Promise<SessionRecord[]> {
  const d = await db();
  const all = (await d.getAll(STORE_NAME)) as SessionRecord[];
  return all.sort((a, b) => b.createdAt - a.createdAt);
}

export async function deleteSession(id: string): Promise<void> {
  const d = await db();
  await d.delete(STORE_NAME, id);
}

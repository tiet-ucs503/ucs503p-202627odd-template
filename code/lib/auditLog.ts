import { createHash } from "node:crypto";
import { appendFile, mkdir } from "node:fs/promises";
import path from "node:path";

export function hashJson(obj: unknown): string {
  return createHash("sha256").update(JSON.stringify(obj)).digest("hex").slice(0, 16);
}

export type AuditEntry = {
  orgId: string | null;
  userId: string | null;
  action: string;
  targetType: string;
  targetId: string | null;
  payloadHash: string;
  modelVersionId?: string | null;
  latencyMs?: number | null;
  status: "ok" | "error";
  error?: string | null;
  meta?: Record<string, unknown>;
};

export async function audit(entry: AuditEntry): Promise<void> {
  try {
    const dir = path.join(process.cwd(), ".solpop-audit");
    await mkdir(dir, { recursive: true });
    const day = new Date().toISOString().slice(0, 10);
    const line = JSON.stringify({ ts: new Date().toISOString(), ...entry }) + "\n";
    await appendFile(path.join(dir, `${day}.jsonl`), line, "utf8");
  } catch {
    // Audit logging is best-effort and must never break requests
  }
}

export async function withAudit<T>(
  base: Omit<AuditEntry, "latencyMs" | "status" | "error">,
  fn: () => Promise<T>
): Promise<T> {
  const t0 = Date.now();
  try {
    const res = await fn();
    void audit({ ...base, latencyMs: Date.now() - t0, status: "ok", error: null });
    return res;
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    void audit({ ...base, latencyMs: Date.now() - t0, status: "error", error: msg });
    throw e;
  }
}

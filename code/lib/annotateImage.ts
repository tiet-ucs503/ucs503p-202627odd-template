import type { PanelAnalysis, Severity } from "./schema";

const SEV_COLOR: Record<Severity, string> = {
  low: "#80ed99",
  medium: "#ffb703",
  high: "#fb8500",
  critical: "#ef233c",
};

export function safeFileStub(panel: PanelAnalysis): string {
  const base = `${panel.panelId}-${panel.fileName.replace(/\.[^.]+$/, "")}`;
  return base.replace(/[^a-z0-9_-]+/gi, "-").toLowerCase();
}

export async function annotatePanelToBlob(
  panel: PanelAnalysis,
  src: string,
  opts?: { format?: string; quality?: number }
): Promise<Blob> {
  const img = new Image();
  img.crossOrigin = "anonymous";
  await new Promise<void>((resolve, reject) => {
    img.onload = () => resolve();
    img.onerror = () => reject(new Error("Failed to load image for annotation"));
    img.src = src;
  });

  const canvas = document.createElement("canvas");
  canvas.width = img.naturalWidth || 1280;
  canvas.height = img.naturalHeight || 720;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas 2D context unavailable");

  ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

  for (const d of panel.defects) {
    if (!d.bbox) continue;
    const [ymin, xmin, ymax, xmax] = d.bbox;
    const x = xmin * canvas.width;
    const y = ymin * canvas.height;
    const w = (xmax - xmin) * canvas.width;
    const h = (ymax - ymin) * canvas.height;
    const color = SEV_COLOR[d.severity] ?? "#ffb703";

    ctx.strokeStyle = color;
    ctx.lineWidth = Math.max(2, Math.round(canvas.width / 400));
    ctx.strokeRect(x, y, w, h);

    const label = `${d.type} (${d.severity})`;
    ctx.font = `600 ${Math.max(12, Math.round(canvas.width / 65))}px ui-monospace, monospace`;
    const pad = 6;
    const textW = ctx.measureText(label).width;
    const labelH = Math.max(18, Math.round(canvas.width / 45));
    const ly = Math.max(0, y - labelH - 2);
    ctx.fillStyle = "rgba(0,0,0,0.75)";
    ctx.fillRect(x, ly, textW + pad * 2, labelH);
    ctx.fillStyle = color;
    ctx.fillText(label, x + pad, ly + labelH - 5);
  }

  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error("Canvas toBlob failed"))),
      opts?.format ?? "image/png",
      opts?.quality ?? 0.92
    );
  });
}

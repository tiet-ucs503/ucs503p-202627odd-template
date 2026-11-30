export type SampleItem = {
  id: string;
  name: string;
  tag: string;
  file: string;
  hint: string;
};

export const SAMPLES: SampleItem[] = [
  {
    id: "01",
    name: "Rooftop Array Alpha",
    tag: "Soiling & Dust",
    file: "/samples/sample-01.webp",
    hint: "Moderate particulate accumulation across lower cell rows with localized bird droppings.",
  },
  {
    id: "02",
    name: "Monocrystalline Module B",
    tag: "Hotspot Risk",
    file: "/samples/sample-02.webp",
    hint: "Thermal discoloration and junction-area stress indicators on mid-string cells.",
  },
  {
    id: "03",
    name: "Commercial String 03",
    tag: "Micro-cracks",
    file: "/samples/sample-03.webp",
    hint: "Snail-trail signatures and diagonal micro-fracture lines near busbars.",
  },
  {
    id: "04",
    name: "Multi-Module Array",
    tag: "Multi-Panel Split",
    file: "/samples/sample-04.webp",
    hint: "Wide aerial view containing multiple PV modules for automated panel segmentation.",
  },
  {
    id: "05",
    name: "Field Module Echo",
    tag: "Shading & Debris",
    file: "/samples/sample-05.webp",
    hint: "Organic leaf debris and partial edge shading along the bottom frame.",
  },
  {
    id: "06",
    name: "Baseline Reference",
    tag: "Healthy / Minor Wear",
    file: "/samples/sample-06.webp",
    hint: "Clean glass surface with minimal weathering for fleet baseline comparison.",
  },
];

export async function loadSamplesByIds(ids: string[]): Promise<File[]> {
  const wanted = SAMPLES.filter((s) => ids.includes(s.id));
  const out: File[] = [];
  for (const s of wanted) {
    try {
      const res = await fetch(s.file);
      if (!res.ok) continue;
      const blob = await res.blob();
      const fileName = `sample-${s.id}.webp`;
      out.push(new File([blob], fileName, { type: blob.type || "image/webp" }));
    } catch {
      // skip unreachable sample
    }
  }
  return out;
}

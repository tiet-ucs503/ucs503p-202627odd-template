import { sqliteTable, text, integer, real } from "drizzle-orm/sqlite-core";

export const orgs = sqliteTable("orgs", {
  id: text("id").primaryKey(),
  slug: text("slug").notNull().unique(),
  name: text("name").notNull(),
  plan: text("plan").notNull().default("free"),
  createdAt: integer("created_at").notNull(),
});

export const shares = sqliteTable("shares", {
  id: text("id").primaryKey(),
  orgId: text("org_id"),
  inspectionId: text("inspection_id"),
  payloadJson: text("payload_json").notNull(),
  expiresAt: integer("expires_at").notNull(),
  createdByUserId: text("created_by_user_id"),
  createdAt: integer("created_at").notNull(),
});

export const inspections = sqliteTable("inspections", {
  id: text("id").primaryKey(),
  orgId: text("org_id").notNull(),
  siteId: text("site_id"),
  kind: text("kind").notNull(),
  sourceFilename: text("source_filename"),
  status: text("status").notNull().default("queued"),
  panelCount: integer("panel_count").notNull().default(0),
  createdAt: integer("created_at").notNull(),
  finishedAt: integer("finished_at"),
  createdByUserId: text("created_by_user_id"),
});

export const panelResults = sqliteTable("panel_results", {
  id: text("id").primaryKey(),
  inspectionId: text("inspection_id").notNull(),
  imageId: text("image_id"),
  moduleId: text("module_id"),
  panelIdString: text("panel_id_string").notNull(),
  panelType: text("panel_type").notNull(),
  conditionScore: integer("condition_score").notNull(),
  cleanlinessScore: integer("cleanliness_score").notNull(),
  effLossPct: real("eff_loss_pct").notNull(),
  observations: text("observations").notNull(),
  imageQuality: text("image_quality").notNull(),
  confidence: real("confidence").notNull(),
  modelVersionId: text("model_version_id"),
  sourceBboxJson: text("source_bbox_json"),
  createdAt: integer("created_at").notNull(),
});

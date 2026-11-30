import React from "react";
import { Document, Page, StyleSheet, Text, View } from "@react-pdf/renderer";
import type { FullAnalysis } from "./schema";

const styles = StyleSheet.create({
  page: {
    padding: 36,
    fontFamily: "Helvetica",
    fontSize: 10,
    color: "#111827",
  },
  header: {
    marginBottom: 18,
    borderBottomWidth: 1,
    borderBottomColor: "#e5e7eb",
    paddingBottom: 10,
  },
  title: {
    fontSize: 20,
    fontWeight: "bold",
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 9,
    color: "#6b7280",
  },
  section: {
    marginBottom: 14,
  },
  sectionTitle: {
    fontSize: 12,
    fontWeight: "bold",
    marginBottom: 6,
    color: "#111827",
  },
  row: {
    flexDirection: "row",
    gap: 12,
    marginBottom: 10,
  },
  statBox: {
    flex: 1,
    padding: 8,
    backgroundColor: "#f9fafb",
    borderWidth: 1,
    borderColor: "#e5e7eb",
    borderRadius: 4,
  },
  statLabel: {
    fontSize: 8,
    color: "#6b7280",
    marginBottom: 2,
  },
  statValue: {
    fontSize: 14,
    fontWeight: "bold",
  },
  panelCard: {
    padding: 8,
    marginBottom: 8,
    borderWidth: 1,
    borderColor: "#e5e7eb",
    borderRadius: 4,
  },
  panelTitle: {
    fontSize: 11,
    fontWeight: "bold",
    marginBottom: 2,
  },
  muted: {
    fontSize: 9,
    color: "#4b5563",
  },
});

export function ReportDocument({
  data,
  sessionId,
}: {
  data: FullAnalysis;
  sessionId: string;
  sourceThumbnails?: Record<string, string>;
}) {
  const { report, panels, generatedAt } = data;
  return React.createElement(
    Document,
    null,
    React.createElement(
      Page,
      { size: "A4", style: styles.page },
      React.createElement(
        View,
        { style: styles.header },
        React.createElement(Text, { style: styles.title }, "SOLPOP · Photovoltaic Inspection Report"),
        React.createElement(
          Text,
          { style: styles.subtitle },
          `Session ${sessionId} · Generated ${new Date(generatedAt).toLocaleString()}`
        )
      ),
      React.createElement(
        View,
        { style: styles.row },
        React.createElement(
          View,
          { style: styles.statBox },
          React.createElement(Text, { style: styles.statLabel }, "Fleet Health"),
          React.createElement(Text, { style: styles.statValue }, `${Math.round(report.fleetHealthScore)}/100`)
        ),
        React.createElement(
          View,
          { style: styles.statBox },
          React.createElement(Text, { style: styles.statLabel }, "Panels Analyzed"),
          React.createElement(Text, { style: styles.statValue }, `${report.panelsAnalyzed}`)
        ),
        React.createElement(
          View,
          { style: styles.statBox },
          React.createElement(Text, { style: styles.statLabel }, "Avg. Eff. Loss"),
          React.createElement(Text, { style: styles.statValue }, `${report.fleetEfficiencyLossPct.toFixed(1)}%`)
        ),
        React.createElement(
          View,
          { style: styles.statBox },
          React.createElement(Text, { style: styles.statLabel }, "Annual Loss"),
          React.createElement(
            Text,
            { style: styles.statValue },
            `${Math.round(report.estimatedAnnualEnergyLossKwhPerKw)} kWh/kW`
          )
        )
      ),
      React.createElement(
        View,
        { style: styles.section },
        React.createElement(Text, { style: styles.sectionTitle }, "Executive Summary"),
        React.createElement(Text, { style: styles.muted }, report.executiveSummary)
      ),
      React.createElement(
        View,
        { style: styles.section },
        React.createElement(Text, { style: styles.sectionTitle }, "Panel Breakdown"),
        ...panels.map((p) =>
          React.createElement(
            View,
            { key: p.panelId, style: styles.panelCard },
            React.createElement(
              Text,
              { style: styles.panelTitle },
              `${p.panelId} · ${p.panelTypeGuess} (Condition ${p.conditionScore}/100, Loss ${p.estimatedTotalEfficiencyLoss.toFixed(1)}%)`
            ),
            React.createElement(Text, { style: styles.muted }, p.observations)
          )
        )
      )
    )
  );
}

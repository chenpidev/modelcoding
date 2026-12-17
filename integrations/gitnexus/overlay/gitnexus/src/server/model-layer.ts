/**
 * Model traceability layer (modelcoding fork overlay).
 *
 * Reads `<repo>/out/trace_graph.json` — the model-side trace graph produced by
 * the modelcoding pipeline (requirement → constraint → oracle → artifact →
 * scenario) — and merges it into the code graph served by `/api/graph`:
 *
 *   - Requirement / Constraint / Scenario become extra nodes (with filePath +
 *     0-based startLine/endLine so clicking them opens the SysML / scenario
 *     source in the existing code inspector);
 *   - Oracle functions (already indexed by GitNexus as code `Function` nodes in
 *     `out/oracles/room_booking.py`) are relabelled `Oracle` — the same node,
 *     so "click oracle → see its code" keeps working;
 *   - modelling edges (HAS_CONSTRAINT, COMPILED_TO, VERIFIES, BINDS,
 *     HAS_SCENARIO, IMPLEMENTS) are added;
 *   - code-to-code CALLS are NOT re-created here: GitNexus's own index emits
 *     them (e.g. book_room -> _new_id, selftest_oracles -> oracle_R*).
 *
 * Nothing is written into the LadybugDB graph database; the overlay is applied
 * when answering `/api/graph` (both the JSON and the NDJSON streaming path).
 */
import fs from 'node:fs';
import path from 'node:path';
import type { GraphNode, GraphRelationship } from 'gitnexus-shared';

interface TraceNode {
  id: string;
  type: string;
  name: string;
  [key: string]: unknown;
}

interface TraceEdge {
  source: string;
  target: string;
  type: string;
}

export interface ModelLayer {
  /** Extra nodes (Requirement / Constraint / Scenario) to append to the graph. */
  nodes: GraphNode[];
  /** Modelling edges to append (endpoints already use GitNexus node ids). */
  relationships: GraphRelationship[];
  /** `${filePath}|${name}` keys of `Function` nodes to relabel as `Oracle`. */
  oracleKeys: Set<string>;
  /** `${filePath}|${name}` keys of `Function` nodes to relabel as `Artifact`. */
  artifactKeys: Set<string>;
}

const REL_TYPE_MAP: Record<string, GraphRelationship['type']> = {
  has_constraint: 'HAS_CONSTRAINT',
  compiled_to: 'COMPILED_TO',
  verifies: 'VERIFIES',
  binds: 'BINDS',
  has_scenario: 'HAS_SCENARIO',
  covers: 'COVERS',
  implements: 'IMPLEMENTS',
  calls: 'CALLS',
};

/** GitNexus id convention for code symbols, e.g. `Function:out/judge/GOLDEN/impl.py:book_room`. */
const codeNodeId = (file: string, name: string): string => `Function:${file}:${name}`;

const numOrUndef = (v: unknown): number | undefined => (typeof v === 'number' ? v : undefined);

export const loadModelLayer = (repoPath: string): ModelLayer | null => {
  if (!repoPath) return null;
  const tracePath = path.join(repoPath, 'out', 'trace_graph.json');
  let raw: string;
  try {
    raw = fs.readFileSync(tracePath, 'utf-8');
  } catch {
    return null;
  }
  let trace: { nodes?: TraceNode[]; edges?: TraceEdge[] };
  try {
    trace = JSON.parse(raw);
  } catch {
    return null;
  }
  if (!Array.isArray(trace?.nodes) || !Array.isArray(trace?.edges) || trace.nodes.length === 0) {
    return null;
  }

  const nodes: GraphNode[] = [];
  const relationships: GraphRelationship[] = [];
  const oracleKeys = new Set<string>();
  const artifactKeys = new Set<string>();
  const idMap = new Map<string, string>();

  for (const tn of trace.nodes) {
    if (!tn || typeof tn !== 'object' || typeof tn.id !== 'string') continue;
    const name = String(tn.name ?? '');
    const type = String(tn.type ?? '');

    if (type === 'requirement') {
      const qualified = String(tn.qualified ?? name);
      const gid = `Requirement:${qualified}`;
      idMap.set(tn.id, gid);
      nodes.push({
        id: gid,
        label: 'Requirement',
        properties: {
          name,
          filePath: String(tn.filePath ?? 'model/RoomBooking.sysml'),
          startLine: numOrUndef(tn.startLine),
          endLine: numOrUndef(tn.endLine),
          modelElement: qualified,
          constraint: String(tn.constraint ?? ''),
          layer: 'model',
        },
      });
    } else if (type === 'constraint') {
      const gid = `Constraint:${name}`;
      idMap.set(tn.id, gid);
      nodes.push({
        id: gid,
        label: 'Constraint',
        properties: {
          name,
          filePath: String(tn.filePath ?? 'model/RoomBooking.sysml'),
          startLine: numOrUndef(tn.startLine),
          endLine: numOrUndef(tn.endLine),
          expr: String(tn.expr ?? ''),
          operators: Array.isArray(tn.operators) ? tn.operators : [],
          layer: 'model',
        },
      });
    } else if (type === 'scenario') {
      const gid = `Scenario:${name}`;
      idMap.set(tn.id, gid);
      nodes.push({
        id: gid,
        label: 'Scenario',
        properties: {
          name,
          filePath: String(tn.filePath ?? 'out/scenarios/room_booking.json'),
          startLine: numOrUndef(tn.startLine),
          endLine: numOrUndef(tn.endLine),
          target: String(tn.target ?? ''),
          derived_from: String(tn.derived_from ?? ''),
          layer: 'model',
        },
      });
    } else if (type === 'oracle' || type === 'artifact' || type === 'function') {
      const file = String(tn.file ?? '');
      if (file && name) {
        if (type === 'oracle') oracleKeys.add(`${file}|${name}`);
        if (type === 'artifact') artifactKeys.add(`${file}|${name}`);
        idMap.set(tn.id, codeNodeId(file, name));
      }
    }
  }

  const seen = new Set<string>();
  for (const te of trace.edges) {
    if (!te || typeof te !== 'object') continue;
    const source = idMap.get(te.source);
    const target = idMap.get(te.target);
    if (!source || !target) continue;
    const type = REL_TYPE_MAP[String(te.type ?? '')];
    if (!type) continue;
    const key = `${source}|${type}|${target}`;
    if (seen.has(key)) continue;
    seen.add(key);
    relationships.push({
      id: `${source}_${type}_${target}`,
      sourceId: source,
      targetId: target,
      type,
      confidence: 1,
      reason: 'model-trace',
    });
  }

  return { nodes, relationships, oracleKeys, artifactKeys };
};

/** Relabel `Function` nodes that the trace graph treats as oracles / artifacts. */
export const relabelModelNodes = (
  graph: { nodes: GraphNode[] },
  layer: ModelLayer | null,
): void => {
  if (!layer || (layer.oracleKeys.size === 0 && layer.artifactKeys.size === 0)) return;
  for (const n of graph.nodes) {
    if (n.label !== 'Function') continue;
    const key = `${n.properties.filePath}|${n.properties.name}`;
    if (layer.oracleKeys.has(key)) {
      n.label = 'Oracle';
      n.properties.layer = 'model';
    } else if (layer.artifactKeys.has(key)) {
      n.label = 'Artifact';
      n.properties.layer = 'model';
    }
  }
};

/** Merge the model overlay into an in-memory graph (non-streaming /api/graph). */
export const applyModelLayerToGraph = (
  graph: { nodes: GraphNode[]; relationships: GraphRelationship[] },
  layer: ModelLayer | null,
): void => {
  if (!layer) return;
  relabelModelNodes(graph, layer);

  const nodeIds = new Set(graph.nodes.map((n) => n.id));
  for (const n of layer.nodes) {
    if (!nodeIds.has(n.id)) {
      nodeIds.add(n.id);
      graph.nodes.push(n);
    }
  }

  const relKeys = new Set(graph.relationships.map((r) => `${r.sourceId}|${r.type}|${r.targetId}`));
  for (const r of layer.relationships) {
    const key = `${r.sourceId}|${r.type}|${r.targetId}`;
    if (relKeys.has(key)) continue;
    relKeys.add(key);
    graph.relationships.push(r);
  }
};

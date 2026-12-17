import Graph, { MultiGraph } from 'graphology';
import type { NodeLabel } from 'gitnexus-shared';
import type { KnowledgeGraph } from '../core/graph/types';
import { EDGE_INFO, NODE_COLORS, NODE_SIZES, getCommunityColor } from './constants';
import { calculateTreeLayout } from './tree-layout';
import { calculateCirclesLayout } from './circles-layout';

export interface SigmaNodeAttributes {
  x: number;
  y: number;
  size: number;
  color: string;
  label: string;
  nodeType: NodeLabel;
  filePath: string;
  startLine?: number;
  endLine?: number;
  hidden?: boolean;
  forceLabel?: boolean;
  zIndex?: number;
  highlighted?: boolean;
  mass?: number; // ForceAtlas2 mass - higher = more repulsion
  treeAnchorX?: number;
  treeAnchorY?: number;
  treeLayer?: number;
  circlesAnchorX?: number;
  circlesAnchorY?: number;
  circlesRing?: number;
  circlesAnchorAngle?: number;
  community?: string | number; // Stable community ID or legacy numeric index
  communityColor?: string; // Color assigned by community
}

export interface SigmaEdgeAttributes {
  size: number;
  color: string;
  label?: string;
  forceLabel?: boolean;
  relationType: string;
  type?: string;
  curvature?: number;
  zIndex?: number;
  isHierarchyEdge?: boolean;
}

/**
 * Get node size scaled for graph density
 * Uses lower minimums to maintain hierarchy visibility even in huge graphs
 */
const getScaledNodeSize = (baseSize: number, nodeCount: number): number => {
  // Scale factor decreases as graph gets larger
  // But a minimum is used that preserves relative differences
  if (nodeCount > 50000) return Math.max(1, baseSize * 0.4);
  if (nodeCount > 20000) return Math.max(1.5, baseSize * 0.5);
  if (nodeCount > 5000) return Math.max(2, baseSize * 0.65);
  if (nodeCount > 1000) return Math.max(2.5, baseSize * 0.8);
  return baseSize;
};

/**
 * Get mass for node type - higher mass = more repulsion in ForceAtlas2
 * Folders get MUCH higher mass so they spread out and pull their files with them
 */
const getNodeMass = (nodeType: NodeLabel, nodeCount: number): number => {
  // Scale mass based on graph size
  const baseMassMultiplier = nodeCount > 5000 ? 2 : nodeCount > 1000 ? 1.5 : 1;

  switch (nodeType) {
    case 'Project':
      return 50 * baseMassMultiplier; // Heaviest - anchors everything
    case 'Package':
      return 30 * baseMassMultiplier; // Very heavy
    case 'Module':
      return 20 * baseMassMultiplier; // Heavy
    case 'Folder':
      return 15 * baseMassMultiplier; // Heavy - blasts folders apart!
    case 'File':
      return 3 * baseMassMultiplier; // Medium - follows folders
    case 'Class':
    case 'Interface':
      return 5 * baseMassMultiplier; // Medium-heavy
    case 'Function':
    case 'Method':
      return 2 * baseMassMultiplier; // Light
    default:
      return 1; // Default mass
  }
};

/**
 * Converts the KnowledgeGraph to a graphology Graph for Sigma.js
 * Folders are positioned in a wide spread, children positioned NEAR their parents
 *
 * @param knowledgeGraph - The knowledge graph to convert
 * @param communityMemberships - Optional node-to-community map; defaults to MEMBER_OF relationships
 */
export const knowledgeGraphToGraphology = (
  knowledgeGraph: KnowledgeGraph,
  communityMemberships?: Map<string, string | number>,
): Graph<SigmaNodeAttributes, SigmaEdgeAttributes> => {
  const graph = new Graph<SigmaNodeAttributes, SigmaEdgeAttributes>();
  const nodeCount = knowledgeGraph.nodes.length;

  // Build parent-child map from hierarchy relationships
  // CONTAINS: Folder -> File
  // DEFINES: File -> Function/Class/Interface/Method
  // parent -> children (used only for initial spatial seeding before FA2 runs)
  const parentToChildren = new Map<string, string[]>();
  // child -> parent
  const childToParent = new Map<string, string>();

  // IMPORTS is not a true structural hierarchy, but treating it as a spatial
  // seed helps FA2 converge for import-heavy codebases: files that import each
  // other start near each other, so the simulation doesn't have to close many
  // long cross-package springs from scratch.
  const spatialSeedRelations = new Set(['CONTAINS', 'DEFINES', 'IMPORTS']);

  knowledgeGraph.relationships.forEach((rel) => {
    // These relationships determine initial node positions (not graph semantics)
    if (spatialSeedRelations.has(rel.type)) {
      // source CONTAINS/DEFINES/IMPORTS target → source acts as spatial parent
      if (!parentToChildren.has(rel.sourceId)) {
        parentToChildren.set(rel.sourceId, []);
      }
      parentToChildren.get(rel.sourceId)!.push(rel.targetId);
      childToParent.set(rel.targetId, rel.sourceId);
    }
  });

  // Create node lookup
  const nodeMap = new Map<string, (typeof knowledgeGraph.nodes)[number]>();
  for (const node of knowledgeGraph.nodes) nodeMap.set(node.id, node);

  if (!communityMemberships) {
    communityMemberships = new Map();
    for (const rel of knowledgeGraph.relationships) {
      if (rel.type === 'MEMBER_OF' && nodeMap.get(rel.targetId)?.label === 'Community') {
        communityMemberships.set(rel.sourceId, rel.targetId);
      }
    }
  }

  // Separate structural nodes (folders, packages) from content nodes
  const structuralTypes = new Set(['Project', 'Package', 'Module', 'Folder']);
  const structuralNodes = knowledgeGraph.nodes.filter((n) => structuralTypes.has(n.label));

  // Much wider spread for structural nodes - this is the key!
  const structuralSpread = Math.sqrt(nodeCount) * 40;
  // Small jitter for children around their parent
  const childJitter = Math.sqrt(nodeCount) * 3;

  // === CLUSTER-BASED POSITIONING ===
  // Calculate cluster centers - each cluster gets a region of the graph
  const clusterCenters = new Map<string | number, { x: number; y: number; color: string }>();
  if (communityMemberships && communityMemberships.size > 0) {
    // Find unique community IDs
    const communities = new Set(communityMemberships.values());
    const communityCount = communities.size;
    const clusterSpread = structuralSpread * 0.8; // Clusters spread across 80% of graph

    // Position cluster centers using golden angle for even distribution
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    let idx = 0;
    communities.forEach((communityId) => {
      const angle = idx * goldenAngle;
      const radius = clusterSpread * Math.sqrt((idx + 1) / communityCount);
      clusterCenters.set(communityId, {
        x: radius * Math.cos(angle),
        y: radius * Math.sin(angle),
        color: getCommunityColor(communityId),
      });
      idx++;
    });
  }
  // Jitter within cluster (tighter than childJitter)
  const clusterJitter = Math.sqrt(nodeCount) * 1.5;

  // Store positions for parent lookup
  const nodePositions = new Map<string, { x: number; y: number }>();

  // Position structural nodes (folders, etc.) in a wide radial pattern FIRST
  structuralNodes.forEach((node, index) => {
    // Use golden angle for even distribution
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    const angle = index * goldenAngle;
    const radius = structuralSpread * Math.sqrt((index + 1) / Math.max(structuralNodes.length, 1));

    // Add some randomness to prevent perfect patterns
    const jitter = structuralSpread * 0.15;
    const x = radius * Math.cos(angle) + (Math.random() - 0.5) * jitter;
    const y = radius * Math.sin(angle) + (Math.random() - 0.5) * jitter;

    nodePositions.set(node.id, { x, y });

    const baseSize = NODE_SIZES[node.label] || 8;
    const scaledSize = getScaledNodeSize(baseSize, nodeCount);

    // Structural nodes keep their type-based color
    graph.addNode(node.id, {
      x,
      y,
      size: scaledSize,
      color: NODE_COLORS[node.label] || '#9ca3af',
      label: node.properties.name,
      nodeType: node.label,
      filePath: node.properties.filePath,
      startLine: node.properties.startLine,
      endLine: node.properties.endLine,
      hidden: false,
      mass: getNodeMass(node.label, nodeCount),
    });
  });

  // Process remaining nodes in HIERARCHY ORDER (parents before children)
  // Use BFS starting from structural nodes to ensure parents are positioned first
  const symbolTypes = new Set(['Function', 'Class', 'Method', 'Interface']);
  const addNodeWithPosition = (nodeId: string) => {
    if (graph.hasNode(nodeId)) return;

    const node = nodeMap.get(nodeId);
    if (!node) return;

    let x: number, y: number;

    // Check if this is a symbol node with a community assignment
    const communityIndex = communityMemberships?.get(nodeId);
    const clusterCenter = communityIndex !== undefined ? clusterCenters.get(communityIndex) : null;

    if (clusterCenter && symbolTypes.has(node.label)) {
      // CLUSTER-BASED POSITIONING: Position near cluster center with tight jitter
      x = clusterCenter.x + (Math.random() - 0.5) * clusterJitter;
      y = clusterCenter.y + (Math.random() - 0.5) * clusterJitter;
    } else {
      // HIERARCHY-BASED POSITIONING: Position near parent
      const parentId = childToParent.get(nodeId);
      const parentPos = parentId ? nodePositions.get(parentId) : null;

      if (parentPos) {
        x = parentPos.x + (Math.random() - 0.5) * childJitter;
        y = parentPos.y + (Math.random() - 0.5) * childJitter;
      } else {
        // No parent found - position randomly but still spread out
        x = (Math.random() - 0.5) * structuralSpread * 0.5;
        y = (Math.random() - 0.5) * structuralSpread * 0.5;
      }
    }

    nodePositions.set(nodeId, { x, y });

    const baseSize = NODE_SIZES[node.label] || 8;
    const scaledSize = getScaledNodeSize(baseSize, nodeCount);

    // Check if this node has a community assignment (reuse communityIndex from above)
    const hasCommunity = communityIndex !== undefined;

    // Symbol nodes get colored by community if available
    const usesCommunityColor = hasCommunity && symbolTypes.has(node.label);
    const nodeColor = usesCommunityColor
      ? clusterCenter!.color
      : NODE_COLORS[node.label] || '#9ca3af';

    graph.addNode(nodeId, {
      x,
      y,
      size: scaledSize,
      color: nodeColor,
      label: node.properties.name,
      nodeType: node.label,
      filePath: node.properties.filePath,
      startLine: node.properties.startLine,
      endLine: node.properties.endLine,
      hidden: false,
      mass: getNodeMass(node.label, nodeCount),
      community: communityIndex,
      communityColor: clusterCenter?.color,
    });
  };

  // BFS from structural nodes - this ensures parent is ALWAYS positioned before child
  const visited = new Set(structuralNodes.map((n) => n.id));

  // Set iteration visits appended children in insertion order, serving as the
  // BFS queue without shifting an array or retaining a second list of node IDs.
  for (const currentId of visited) {
    // Get children of current node and add them
    const children = parentToChildren.get(currentId) || [];
    for (const childId of children) {
      if (!visited.has(childId)) {
        visited.add(childId);
        addNodeWithPosition(childId);
      }
    }
  }

  // Add any orphan nodes that weren't reached (no parent relationship)
  knowledgeGraph.nodes.forEach((node) => {
    if (!graph.hasNode(node.id)) {
      addNodeWithPosition(node.id);
    }
  });

  // Add edges with distinct colors per relationship type
  const edgeBaseSize = nodeCount > 20000 ? 0.4 : nodeCount > 5000 ? 0.6 : 1.0;

  // Edge styles - each relationship type has a DISTINCT color for clarity
  // Using varied hues so relationships are easily distinguishable
  const EDGE_STYLES: Record<string, { color: string; sizeMultiplier: number }> = {
    // STRUCTURAL - Greens (folder/file hierarchy)
    CONTAINS: { color: '#2d5a3d', sizeMultiplier: 0.4 }, // Forest green - folder contains

    // DEFINITIONS - Cyan/Teal (code definitions)
    DEFINES: { color: '#0e7490', sizeMultiplier: 0.5 }, // Cyan - file defines function/class

    // DEPENDENCIES - Blue (imports between files)
    IMPORTS: { color: '#1d4ed8', sizeMultiplier: 0.6 }, // Blue - file imports file

    // FUNCTION FLOW - Purple (call graph)
    CALLS: { color: '#7c3aed', sizeMultiplier: 0.8 }, // Violet - function calls

    // TYPE RELATIONSHIPS - Warm colors (OOP)
    EXTENDS: { color: '#c2410c', sizeMultiplier: 1.0 }, // Orange - extension
    IMPLEMENTS: { color: '#be185d', sizeMultiplier: 0.9 }, // Pink - interface implementation

    // KOTLIN/JAVA HIERARCHY — same hues as their logical equivalents so force
    // mode renders these consistently with tree/circles view.
    HAS_METHOD: { color: EDGE_INFO.DEFINES.color, sizeMultiplier: 0.4 }, // Class→Method (≈ DEFINES)
    HAS_PROPERTY: { color: EDGE_INFO.CONTAINS.color, sizeMultiplier: 0.35 }, // Class→Property (≈ CONTAINS)

    // MODEL TRACEABILITY (modelcoding fork overlay)
    HAS_CONSTRAINT: { color: '#f59e0b', sizeMultiplier: 0.7 },
    COMPILED_TO: { color: '#10b981', sizeMultiplier: 0.7 },
    VERIFIES: { color: '#3b82f6', sizeMultiplier: 0.7 },
    BINDS: { color: '#14b8a6', sizeMultiplier: 0.8 },
    HAS_SCENARIO: { color: '#f43f5e', sizeMultiplier: 0.4 },
  };

  // Two-pass insertion so hierarchy/DEFINES edges are drawn first (behind)
  // and cross-edges (CALLS, IMPORTS, EXTENDS) are drawn on top.
  const BACKGROUND_EDGE_TYPES = new Set(['CONTAINS', 'DEFINES', 'HAS_METHOD', 'HAS_PROPERTY']);

  const addEdge = (rel: (typeof knowledgeGraph.relationships)[number]) => {
    if (!graph.hasNode(rel.sourceId) || !graph.hasNode(rel.targetId)) return;
    if (graph.hasEdge(rel.sourceId, rel.targetId)) return;
    const style = EDGE_STYLES[rel.type] || { color: '#4a4a5a', sizeMultiplier: 0.5 };
    const curvature = 0.12 + Math.random() * 0.08;
    graph.addEdge(rel.sourceId, rel.targetId, {
      size: edgeBaseSize * style.sizeMultiplier,
      color: style.color,
      relationType: rel.type,
      type: 'curved',
      curvature,
    });
  };

  // Pass 1: background (hierarchy) edges — rendered behind
  knowledgeGraph.relationships.forEach((rel) => {
    if (BACKGROUND_EDGE_TYPES.has(rel.type)) addEdge(rel);
  });
  // Pass 2: foreground (cross) edges — rendered on top
  knowledgeGraph.relationships.forEach((rel) => {
    if (!BACKGROUND_EDGE_TYPES.has(rel.type)) addEdge(rel);
  });

  return graph;
};

export const knowledgeGraphToTreeGraphology = (
  knowledgeGraph: KnowledgeGraph,
): Graph<SigmaNodeAttributes, SigmaEdgeAttributes> => {
  const graph = new MultiGraph<SigmaNodeAttributes, SigmaEdgeAttributes>();
  const nodeCount = knowledgeGraph.nodes.length;
  const positions = calculateTreeLayout(knowledgeGraph);

  // Add nodes with tree positions
  for (const node of knowledgeGraph.nodes) {
    const pos = positions.get(node.id);
    if (!pos) continue;

    const baseSize = NODE_SIZES[node.label] || 8;
    const scaledSize = getScaledNodeSize(baseSize, nodeCount);
    const finalSize = Math.max(2, pos.size * (scaledSize / baseSize));

    graph.addNode(node.id, {
      x: pos.x,
      y: pos.y,
      size: finalSize,
      color: NODE_COLORS[node.label] || '#9ca3af',
      label: node.properties.name,
      nodeType: node.label,
      filePath: node.properties.filePath,
      startLine: node.properties.startLine,
      endLine: node.properties.endLine,
      hidden: false,
      mass: 1, // No force layout in tree view
      treeAnchorX: pos.x,
      treeAnchorY: pos.y,
      treeLayer: pos.depth,
    });
  }

  // Add edges with tree-specific styling
  const edgeBaseSize = nodeCount > 20000 ? 0.4 : nodeCount > 5000 ? 0.6 : 1.0;

  const HIERARCHY_EDGE_STYLES: Record<string, { color: string; sizeMultiplier: number }> = {
    CONTAINS: { color: EDGE_INFO.CONTAINS.color, sizeMultiplier: 0.3 },
    DEFINES: { color: EDGE_INFO.DEFINES.color, sizeMultiplier: 0.3 },
    HAS_METHOD: { color: EDGE_INFO.DEFINES.color, sizeMultiplier: 0.3 }, // Kotlin Class→Method hierarchy
    HAS_PROPERTY: { color: EDGE_INFO.CONTAINS.color, sizeMultiplier: 0.25 }, // Kotlin Class→Property hierarchy
  };

  const CROSS_EDGE_STYLES: Record<string, { color: string; sizeMultiplier: number }> = {
    IMPORTS: { color: EDGE_INFO.IMPORTS.color, sizeMultiplier: 0.6 },
    CALLS: { color: EDGE_INFO.CALLS.color, sizeMultiplier: 0.8 },
    EXTENDS: { color: EDGE_INFO.EXTENDS.color, sizeMultiplier: 1.0 },
    IMPLEMENTS: { color: EDGE_INFO.IMPLEMENTS.color, sizeMultiplier: 0.9 },
    // MODEL TRACEABILITY (modelcoding fork overlay)
    HAS_CONSTRAINT: { color: '#f59e0b', sizeMultiplier: 0.7 },
    COMPILED_TO: { color: '#10b981', sizeMultiplier: 0.7 },
    VERIFIES: { color: '#3b82f6', sizeMultiplier: 0.7 },
    BINDS: { color: '#14b8a6', sizeMultiplier: 0.8 },
    HAS_SCENARIO: { color: '#f43f5e', sizeMultiplier: 0.4 },
  };

  // Two-pass insertion: hierarchy edges first (rendered behind), cross-edges on top.
  // Dedup by relationship ID so CONTAINS + CALLS between the same pair both survive.
  const addedTreeRelIds = new Set<string>();
  const addTreeEdge = (rel: (typeof knowledgeGraph.relationships)[number]) => {
    if (!graph.hasNode(rel.sourceId) || !graph.hasNode(rel.targetId)) return;
    if (addedTreeRelIds.has(rel.id)) return;
    addedTreeRelIds.add(rel.id);
    const isHierarchy = HIERARCHY_EDGE_STYLES[rel.type] !== undefined;
    const style = isHierarchy
      ? HIERARCHY_EDGE_STYLES[rel.type]
      : CROSS_EDGE_STYLES[rel.type] || { color: '#4a4a5a', sizeMultiplier: 0.5 };
    graph.addEdge(rel.sourceId, rel.targetId, {
      size: edgeBaseSize * style.sizeMultiplier,
      color: style.color,
      relationType: rel.type,
      type: 'curved',
      curvature: 0.1 + Math.random() * 0.1,
      isHierarchyEdge: isHierarchy,
    });
  };

  knowledgeGraph.relationships.forEach((rel) => {
    if (HIERARCHY_EDGE_STYLES[rel.type] !== undefined) addTreeEdge(rel);
  });
  knowledgeGraph.relationships.forEach((rel) => {
    if (HIERARCHY_EDGE_STYLES[rel.type] === undefined) addTreeEdge(rel);
  });

  return graph;
};

export const knowledgeGraphToCirclesGraphology = (
  knowledgeGraph: KnowledgeGraph,
): Graph<SigmaNodeAttributes, SigmaEdgeAttributes> => {
  const graph = new MultiGraph<SigmaNodeAttributes, SigmaEdgeAttributes>();
  const nodeCount = knowledgeGraph.nodes.length;
  const positions = calculateCirclesLayout(knowledgeGraph);

  for (const node of knowledgeGraph.nodes) {
    const pos = positions.get(node.id);
    if (!pos) continue;

    const baseSize = NODE_SIZES[node.label] || 8;
    const scaledSize = getScaledNodeSize(baseSize, nodeCount);
    const finalSize = Math.max(2, pos.size * (scaledSize / baseSize));

    graph.addNode(node.id, {
      x: pos.x,
      y: pos.y,
      size: finalSize,
      color: NODE_COLORS[node.label] || '#9ca3af',
      label: node.properties.name,
      nodeType: node.label,
      filePath: node.properties.filePath,
      startLine: node.properties.startLine,
      endLine: node.properties.endLine,
      hidden: false,
      mass: 1,
      circlesAnchorX: pos.x,
      circlesAnchorY: pos.y,
      circlesRing: pos.ring,
      circlesAnchorAngle: pos.angle,
    });
  }

  const edgeBaseSize = nodeCount > 20000 ? 0.4 : nodeCount > 5000 ? 0.6 : 1.0;

  // Reuse the same edge style maps as tree view
  const HIERARCHY_EDGE_STYLES: Record<string, { color: string; sizeMultiplier: number }> = {
    CONTAINS: { color: EDGE_INFO.CONTAINS.color, sizeMultiplier: 0.3 },
    DEFINES: { color: EDGE_INFO.DEFINES.color, sizeMultiplier: 0.3 },
    HAS_METHOD: { color: EDGE_INFO.DEFINES.color, sizeMultiplier: 0.3 },
    HAS_PROPERTY: { color: EDGE_INFO.CONTAINS.color, sizeMultiplier: 0.25 },
  };

  const CROSS_EDGE_STYLES: Record<string, { color: string; sizeMultiplier: number }> = {
    IMPORTS: { color: EDGE_INFO.IMPORTS.color, sizeMultiplier: 0.6 },
    CALLS: { color: EDGE_INFO.CALLS.color, sizeMultiplier: 0.8 },
    EXTENDS: { color: EDGE_INFO.EXTENDS.color, sizeMultiplier: 1.0 },
    IMPLEMENTS: { color: EDGE_INFO.IMPLEMENTS.color, sizeMultiplier: 0.9 },
    // MODEL TRACEABILITY (modelcoding fork overlay)
    HAS_CONSTRAINT: { color: '#f59e0b', sizeMultiplier: 0.7 },
    COMPILED_TO: { color: '#10b981', sizeMultiplier: 0.7 },
    VERIFIES: { color: '#3b82f6', sizeMultiplier: 0.7 },
    BINDS: { color: '#14b8a6', sizeMultiplier: 0.8 },
    HAS_SCENARIO: { color: '#f43f5e', sizeMultiplier: 0.4 },
  };

  // Two-pass insertion: hierarchy edges first (rendered behind), cross-edges on top.
  // Dedup by relationship ID so CONTAINS + CALLS between the same pair both survive.
  const addedCirclesRelIds = new Set<string>();
  const addCirclesEdge = (rel: (typeof knowledgeGraph.relationships)[number]) => {
    if (!graph.hasNode(rel.sourceId) || !graph.hasNode(rel.targetId)) return;
    if (addedCirclesRelIds.has(rel.id)) return;
    addedCirclesRelIds.add(rel.id);
    const isHierarchy = HIERARCHY_EDGE_STYLES[rel.type] !== undefined;
    const style = isHierarchy
      ? HIERARCHY_EDGE_STYLES[rel.type]
      : CROSS_EDGE_STYLES[rel.type] || { color: '#4a4a5a', sizeMultiplier: 0.5 };
    graph.addEdge(rel.sourceId, rel.targetId, {
      size: edgeBaseSize * style.sizeMultiplier,
      color: style.color,
      relationType: rel.type,
      type: 'curved',
      curvature: 0.1 + Math.random() * 0.1,
      isHierarchyEdge: isHierarchy,
    });
  };

  knowledgeGraph.relationships.forEach((rel) => {
    if (HIERARCHY_EDGE_STYLES[rel.type] !== undefined) addCirclesEdge(rel);
  });
  knowledgeGraph.relationships.forEach((rel) => {
    if (HIERARCHY_EDGE_STYLES[rel.type] === undefined) addCirclesEdge(rel);
  });

  return graph;
};

/**
 * Model traceability ("trace chain") layout — modelcoding fork overlay.
 *
 * Keeps only the model layer (Requirement / Constraint / Oracle / Scenario) plus
 * the artifacts and functions they bind / call, and lays them out in columns:
 *
 *   Requirement → Constraint → Scenario / Oracle → Artifact → called Function
 *   (scenarios moved to their own column after constraints; each column has a header)
 *
 * The rest of the code graph is left out of this view — switch to the other
 * layouts to explore it. Positions are static; no force layout is run.
 */
export const knowledgeGraphToTraceGraphology = (
  knowledgeGraph: KnowledgeGraph,
): Graph<SigmaNodeAttributes, SigmaEdgeAttributes> => {
  const graph = new Graph<SigmaNodeAttributes, SigmaEdgeAttributes>();
  const byId = new Map(knowledgeGraph.nodes.map((n) => [n.id, n]));
  const isModelLabel = (label: string) =>
    label === 'Requirement' || label === 'Constraint' || label === 'Oracle' || label === 'Artifact' || label === 'Scenario';

  const binds = knowledgeGraph.relationships.filter((r) => r.type === 'BINDS');
  const artifactIds = new Set(binds.map((r) => r.targetId).filter((id) => byId.has(id)));
  const calls = knowledgeGraph.relationships.filter((r) => r.type === 'CALLS' && artifactIds.has(r.sourceId));
  const fnIds = new Set(
    calls.map((r) => r.targetId).filter((id) => byId.has(id) && !artifactIds.has(id)),
  );

  const keep = new Set<string>();
  knowledgeGraph.nodes.forEach((n) => {
    if (n.label === 'Requirement' || n.label === 'Constraint' || n.label === 'Oracle' || n.label === 'Artifact' || n.label === 'Scenario') {
      keep.add(n.id);
    }
  });
  artifactIds.forEach((id) => keep.add(id));
  fnIds.forEach((id) => keep.add(id));
  if (keep.size === 0) return graph;

  const XR = 0, XC = 200, XS = 400, XO = 600, XA = 800, XF = 1000, ROW = 130;
  const pos = new Map<string, { x: number; y: number }>();
  const avg = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / Math.max(xs.length, 1);

  // Requirements: one row each, sorted by name (R1 … R5).
  const reqs = knowledgeGraph.nodes
    .filter((n) => n.label === 'Requirement')
    .sort((a, b) => a.properties.name.localeCompare(b.properties.name));
  const reqY = new Map<string, number>();
  reqs.forEach((r, i) => {
    // R1 on top: the sigma view renders positive y upwards, so R1 gets +y
    const y = ((reqs.length - 1) / 2 - i) * ROW;
    reqY.set(r.id, y);
    pos.set(r.id, { x: XR, y });
  });

  const groupY = (relType: string, sourceY: Map<string, number>) => {
    const acc = new Map<string, number[]>();
    for (const rel of knowledgeGraph.relationships) {
      if (rel.type !== relType || !keep.has(rel.targetId)) continue;
      const sy = sourceY.get(rel.sourceId);
      if (sy === undefined) continue;
      const list = acc.get(rel.targetId);
      if (list) list.push(sy);
      else acc.set(rel.targetId, [sy]);
    }
    return acc;
  };

  // Constraint on the row of its requirement (HAS_CONSTRAINT: Requirement → Constraint).
  const conAcc = groupY('HAS_CONSTRAINT', reqY);
  const conY = new Map<string, number>();
  knowledgeGraph.nodes.forEach((n) => {
    if (n.label !== 'Constraint') return;
    const y = avg(conAcc.get(n.id) ?? [0]);
    conY.set(n.id, y);
    pos.set(n.id, { x: XC, y });
  });

  // Oracle follows its constraint (COMPILED_TO: Constraint → Oracle).
  const oracleAcc = groupY('COMPILED_TO', conY);
  const oracleY = new Map<string, number>();
  knowledgeGraph.nodes.forEach((n) => {
    if (n.label !== 'Oracle') return;
    const y = avg(oracleAcc.get(n.id) ?? [0]);
    oracleY.set(n.id, y);
    pos.set(n.id, { x: XO, y });
  });

  // Artifact follows the oracle(s) binding it (BINDS: Oracle → Artifact).
  const artAcc = groupY('BINDS', oracleY);
  const artY = new Map<string, number>();
  knowledgeGraph.nodes.forEach((n) => {
    if (n.label !== 'Artifact') return;
    const y = avg(artAcc.get(n.id) ?? [0]);
    artY.set(n.id, y);
    pos.set(n.id, { x: XA, y });
  });

  // Function called by an artifact (CALLS: Artifact → Function).
  const fnAcc = groupY('CALLS', artY);
  fnIds.forEach((id) => {
    if (pos.has(id)) return;
    pos.set(id, { x: XF, y: avg(fnAcc.get(id) ?? [0]) });
  });

  // Scenarios sit in their own column after constraints, stacked below their
  // requirement row (HAS_SCENARIO: Requirement → Scenario).
  const scenByReq = new Map<string, string[]>();
  for (const rel of knowledgeGraph.relationships) {
    if (rel.type !== 'HAS_SCENARIO' || !keep.has(rel.targetId) || !reqY.has(rel.sourceId)) continue;
    const list = scenByReq.get(rel.sourceId);
    if (list) list.push(rel.targetId);
    else scenByReq.set(rel.sourceId, [rel.targetId]);
  }
  scenByReq.forEach((ids, reqId) => {
    const baseY = reqY.get(reqId) ?? 0;
    ids.forEach((id, k) => {
      pos.set(id, { x: XS, y: baseY - 30 - k * 22 });
    });
  });

  // Labels drawn on the main forward edges. HAS_SCENARIO and the two back-edges
  // (VERIFIES / IMPLEMENTS) are explained in the bottom relation legend instead:
  // their labels would sit on top of the scenario column nodes.
  const TRACE_EDGE_LABELS: Record<string, string> = {
    HAS_CONSTRAINT: '约束',
    COMPILED_TO: '编译',
    BINDS: '绑定',
    CALLS: '调用',
  };

  const TRACE_EDGE_STYLES: Record<string, { color: string; sizeMultiplier: number }> = {
    HAS_CONSTRAINT: { color: '#f59e0b', sizeMultiplier: 0.7 },
    COMPILED_TO: { color: '#10b981', sizeMultiplier: 0.7 },
    VERIFIES: { color: '#3b82f6', sizeMultiplier: 0.5 },
    BINDS: { color: '#14b8a6', sizeMultiplier: 0.8 },
    HAS_SCENARIO: { color: '#f43f5e', sizeMultiplier: 0.35 },
    IMPLEMENTS: { color: EDGE_INFO.IMPLEMENTS.color, sizeMultiplier: 0.5 },
    CALLS: { color: EDGE_INFO.CALLS.color, sizeMultiplier: 0.8 },
  };

  for (const id of keep) {
    const node = byId.get(id);
    if (!node) continue;
    const p = pos.get(id) ?? { x: 0, y: 0 };
    const TRACE_SIZES: Record<string, number> = {
      Requirement: 16,
      Constraint: 14,
      Oracle: 12,
      Artifact: 13,
      Function: 13,
      Scenario: 12,
    };
    graph.addNode(id, {
      x: p.x,
      y: p.y,
      size: TRACE_SIZES[node.label] || 9,
      color: NODE_COLORS[node.label] || '#9ca3af',
      label: node.properties.name,
      nodeType: node.label,
      filePath: node.properties.filePath,
      startLine: node.properties.startLine,
      endLine: node.properties.endLine,
      hidden: false,
      // Trace nodes all carry meaningful labels (scenario names included) —
      // force them visible so label density heuristics do not drop them.
      forceLabel: true,
      mass: 1,
    });
  }

  // Column headers drawn in-canvas: make the reading order explicit.
  //   需求 → 约束 → 场景 → 判据 → 工件 → 调用函数
  const headerDefs: Array<{ x: number; label: string }> = [
    { x: XR, label: '① 需求' },
    { x: XC, label: '② 约束' },
    { x: XS, label: '③ 场景' },
    { x: XO, label: '④ 判据' },
    { x: XA, label: '⑤ 工件' },
    { x: XF, label: '⑥ 调用函数' },
  ];
  const headerY = Math.max(...Array.from(reqY.values())) + 56;
  headerDefs.forEach((h, i) => pos.set(`__trace_hdr_${i}`, { x: h.x, y: headerY }));

  // Hidden padding nodes: sigma fits the whole graph extent to the viewport, so
  // these leave breathing room for the top view tabs / bottom legend / labels.
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  pos.forEach(({ x, y }) => {
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  });
  const padMidX = (minX + maxX) / 2;
  const padMidY = (minY + maxY) / 2;
  headerDefs.forEach((h, i) => {
    graph.addNode(`__trace_hdr_${i}`, {
      x: h.x, y: headerY, size: 0.5, color: '#0a0a12', label: h.label, nodeType: 'StageHeader' as any,
      filePath: '', hidden: false, forceLabel: true, mass: 1,
    });
  });

  [
    [minX - 110, padMidY],
    [maxX + 120, padMidY],
    [padMidX, maxY + 46],
    [padMidX, minY - 120],
  ].forEach(([x, y], i) => {
    graph.addNode(`__trace_pad_${i}`, {
      x, y, size: 1, color: '#000000', label: '', nodeType: 'Spacer' as any,
      filePath: '', hidden: true, mass: 1,
    });
  });

  for (const rel of knowledgeGraph.relationships) {
    if (!keep.has(rel.sourceId) || !keep.has(rel.targetId)) continue;
    if (graph.hasEdge(rel.sourceId, rel.targetId)) continue;
    const style = TRACE_EDGE_STYLES[rel.type] || { color: '#4a4a5a', sizeMultiplier: 0.5 };
    graph.addEdge(rel.sourceId, rel.targetId, {
      size: style.sizeMultiplier,
      color: style.color,
      relationType: rel.type,
      label: TRACE_EDGE_LABELS[rel.type],
      forceLabel: true,
      type: 'curvedArrow',
      curvature: 0.1,
    });
  }

  return graph;
};

/**
 * Filter nodes by visibility - sets hidden attribute
 */
export const filterGraphByLabels = (
  graph: Graph<SigmaNodeAttributes, SigmaEdgeAttributes>,
  visibleLabels: NodeLabel[],
): void => {
  graph.forEachNode((nodeId, attributes) => {
    // Stage headers / padding spacers are chrome, not filterable nodes.
    if ((attributes.nodeType as string) === 'StageHeader' || (attributes.nodeType as string) === 'Spacer') return;
    const isVisible = visibleLabels.includes(attributes.nodeType);
    graph.setNodeAttribute(nodeId, 'hidden', !isVisible);
  });
};

/**
 * Get all nodes within N hops of a starting node
 */
export const getNodesWithinHops = (
  graph: Graph<SigmaNodeAttributes, SigmaEdgeAttributes>,
  startNodeId: string,
  maxHops: number,
): Set<string> => {
  const visited = new Set<string>();
  const queue: { nodeId: string; depth: number }[] = [{ nodeId: startNodeId, depth: 0 }];

  while (queue.length > 0) {
    const { nodeId, depth } = queue.shift()!;

    if (visited.has(nodeId)) continue;
    visited.add(nodeId);

    if (depth < maxHops) {
      graph.forEachNeighbor(nodeId, (neighborId) => {
        if (!visited.has(neighborId)) {
          queue.push({ nodeId: neighborId, depth: depth + 1 });
        }
      });
    }
  }

  return visited;
};

/**
 * Filter nodes by depth from selected node
 */
export const filterGraphByDepth = (
  graph: Graph<SigmaNodeAttributes, SigmaEdgeAttributes>,
  selectedNodeId: string | null,
  maxHops: number | null,
  visibleLabels: NodeLabel[],
): void => {
  if (maxHops === null) {
    filterGraphByLabels(graph, visibleLabels);
    return;
  }

  if (selectedNodeId === null || !graph.hasNode(selectedNodeId)) {
    filterGraphByLabels(graph, visibleLabels);
    return;
  }

  const nodesInRange = getNodesWithinHops(graph, selectedNodeId, maxHops);

  graph.forEachNode((nodeId, attributes) => {
    if ((attributes.nodeType as string) === 'StageHeader' || (attributes.nodeType as string) === 'Spacer') return;
    const isLabelVisible = visibleLabels.includes(attributes.nodeType);
    const isInRange = nodesInRange.has(nodeId);
    graph.setNodeAttribute(nodeId, 'hidden', !isLabelVisible || !isInRange);
  });
};

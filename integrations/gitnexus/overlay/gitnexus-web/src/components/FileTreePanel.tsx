import { useState, useMemo, useCallback, useEffect } from 'react';
import {
  ChevronRight,
  ChevronDown,
  Folder,
  FolderOpen,
  FileCode,
  Search,
  Filter,
  PanelLeftClose,
  PanelLeft,
  Box,
  Braces,
  Variable,
  Hash,
  Target,
  List,
  AtSign,
  Type,
} from '@/lib/lucide-icons';
import { useAppState } from '../hooks/useAppState';
import { useTranslation } from 'react-i18next';
import { FILTERABLE_LABELS, NODE_COLORS, ALL_EDGE_TYPES, EDGE_INFO } from '../lib/constants';
import type { GraphNode, NodeLabel } from 'gitnexus-shared';

// Tree node structure
interface TreeNode {
  id: string;
  name: string;
  type: 'folder' | 'file';
  path: string;
  children: TreeNode[];
  graphNode?: GraphNode;
}

// Build tree from graph nodes
const buildFileTree = (nodes: GraphNode[]): TreeNode[] => {
  const root: TreeNode[] = [];
  const pathMap = new Map<string, TreeNode>();

  // Filter to only folders and files
  const fileNodes = nodes.filter((n) => n.label === 'Folder' || n.label === 'File');

  // Sort by path to ensure parents come before children
  fileNodes.sort((a, b) => a.properties.filePath.localeCompare(b.properties.filePath));

  fileNodes.forEach((node) => {
    const parts = node.properties.filePath.split('/').filter(Boolean);
    let currentPath = '';
    let currentLevel = root;

    parts.forEach((part, index) => {
      currentPath = currentPath ? `${currentPath}/${part}` : part;

      let existing = pathMap.get(currentPath);

      if (!existing) {
        const isLastPart = index === parts.length - 1;
        const isFile = isLastPart && node.label === 'File';

        existing = {
          id: isLastPart ? node.id : currentPath,
          name: part,
          type: isFile ? 'file' : 'folder',
          path: currentPath,
          children: [],
          graphNode: isLastPart ? node : undefined,
        };

        pathMap.set(currentPath, existing);
        currentLevel.push(existing);
      }

      currentLevel = existing.children;
    });
  });

  return root;
};

// Tree item component
interface TreeItemProps {
  node: TreeNode;
  depth: number;
  searchQuery: string;
  onNodeClick: (node: TreeNode) => void;
  expandedPaths: Set<string>;
  toggleExpanded: (path: string) => void;
  selectedPath: string | null;
}

const TreeItem = ({
  node,
  depth,
  searchQuery,
  onNodeClick,
  expandedPaths,
  toggleExpanded,
  selectedPath,
}: TreeItemProps) => {
  const isExpanded = expandedPaths.has(node.path);
  const isSelected = selectedPath === node.path;
  const hasChildren = node.children.length > 0;

  // Filter children based on search (recursive)
  const filteredChildren = useMemo(() => {
    if (!searchQuery) return node.children;
    const searchLower = searchQuery.toLowerCase();
    const matchesSearch = (node: TreeNode, query: string): boolean => {
      if (node.name.toLowerCase().includes(query)) return true;
      return node.children?.some((child) => matchesSearch(child, query)) ?? false;
    };
    return node.children.filter((child) => matchesSearch(child, searchLower));
  }, [node.children, searchQuery]);

  // Check if this node matches search
  const matchesSearch = searchQuery && node.name.toLowerCase().includes(searchQuery.toLowerCase());

  const handleClick = () => {
    if (hasChildren) {
      toggleExpanded(node.path);
    }
    onNodeClick(node);
  };

  return (
    <div>
      <button
        onClick={handleClick}
        className={`relative flex w-full items-center gap-1.5 rounded px-2 py-1 text-left text-sm transition-colors hover:bg-hover ${isSelected ? 'border-l-2 border-amber-400 bg-amber-500/15 text-amber-300' : 'border-l-2 border-transparent text-text-secondary hover:text-text-primary'} ${matchesSearch ? 'bg-accent/10' : ''} `}
        style={{ paddingLeft: `${depth * 12 + 8}px` }}
      >
        {/* Expand/collapse icon */}
        {hasChildren ? (
          isExpanded ? (
            <ChevronDown className="h-3.5 w-3.5 shrink-0 text-text-muted" />
          ) : (
            <ChevronRight className="h-3.5 w-3.5 shrink-0 text-text-muted" />
          )
        ) : (
          <span className="w-3.5" />
        )}

        {/* Node icon */}
        {node.type === 'folder' ? (
          isExpanded ? (
            <FolderOpen className="h-4 w-4 shrink-0" style={{ color: NODE_COLORS.Folder }} />
          ) : (
            <Folder className="h-4 w-4 shrink-0" style={{ color: NODE_COLORS.Folder }} />
          )
        ) : (
          <FileCode className="h-4 w-4 shrink-0" style={{ color: NODE_COLORS.File }} />
        )}

        {/* Name */}
        <span className="truncate font-mono text-xs">{node.name}</span>
      </button>

      {/* Children */}
      {isExpanded && filteredChildren.length > 0 && (
        <div>
          {filteredChildren.map((child) => (
            <TreeItem
              key={child.id}
              node={child}
              depth={depth + 1}
              searchQuery={searchQuery}
              onNodeClick={onNodeClick}
              expandedPaths={expandedPaths}
              toggleExpanded={toggleExpanded}
              selectedPath={selectedPath}
            />
          ))}
        </div>
      )}
    </div>
  );
};

// Icon for node types
const getNodeTypeIcon = (label: NodeLabel) => {
  switch (label) {
    case 'Folder':
      return Folder;
    case 'File':
      return FileCode;
    case 'Class':
      return Box;
    case 'Protocol':
      return Hash;
    case 'Category':
      return Box;
    case 'Function':
      return Braces;
    case 'Method':
      return Braces;
    case 'Interface':
      return Hash;
    case 'Enum':
      return List;
    case 'Type':
      return Type;
    case 'Decorator':
      return AtSign;
    case 'Import':
      return FileCode;
    case 'Variable':
    case 'Property':
      return Variable;
    case 'Const':
      return Target;
    case 'Requirement':
      return Target;
    case 'Constraint':
      return Type;
    case 'Oracle':
      return Braces;
    case 'Artifact':
      return Box;
    case 'Scenario':
      return List;
    default:
      return Variable;
  }
};

interface FileTreePanelProps {
  onFocusNode: (nodeId: string) => void;
}

type StageTab = 'model' | 'oracle' | 'scenario' | 'code';

interface StageTabDef {
  key: StageTab;
  label: string;
  title: string;
  hint: string;
  filePath: string;
  labels: string[];
}

// 追溯链的「环节」：SysML v2 模型 → 判据 → 场景 → 代码（工件 / 被调函数）。
// 点条目即可在代码检查器中打开对应源码并定位到行。
const STAGE_TABS: StageTabDef[] = [
  {
    key: 'model',
    label: 'SysML v2 模型',
    title: 'SysML v2 模型',
    hint: 'model/RoomBooking.sysml · 需求 / 约束定义',
    filePath: 'model/RoomBooking.sysml',
    labels: ['Requirement', 'Constraint'],
  },
  {
    key: 'oracle',
    label: '判据',
    title: '判据（oracle）',
    hint: 'out/oracles/room_booking.py · oracle_* 函数',
    filePath: 'out/oracles/room_booking.py',
    labels: ['Oracle'],
  },
  {
    key: 'scenario',
    label: '场景',
    title: '场景',
    hint: 'out/scenarios/room_booking.json · 场景数据',
    filePath: 'out/scenarios/room_booking.json',
    labels: ['Scenario'],
  },
  {
    key: 'code',
    label: 'LLM生成代码',
    title: 'LLM 生成代码（工件 / 被调函数）',
    hint: 'out/judge/GOLDEN/impl.py · LLM 生成的实现',
    filePath: 'out/judge/GOLDEN/impl.py',
    labels: ['Artifact', 'Function'],
  },
];

const STAGE_KIND_LABEL: Record<string, string> = {
  Requirement: '需求',
  Constraint: '约束',
  Oracle: '判据',
  Scenario: '场景',
  Artifact: '工件',
  Function: '函数',
};

export const FileTreePanel = ({ onFocusNode }: FileTreePanelProps) => {
  const { t } = useTranslation(['common', 'graph']);
  const {
    graph,
    visibleLabels,
    toggleLabelVisibility,
    visibleEdgeTypes,
    toggleEdgeVisibility,
    selectedNode,
    setSelectedNode,
    openCodePanel,
    depthFilter,
    setDepthFilter,
  } = useAppState();

  const [isCollapsed, setIsCollapsed] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedPaths, setExpandedPaths] = useState<Set<string>>(new Set());
  const [activeTab, setActiveTab] = useState<'files' | 'filters'>('files');
  const [stageTab, setStageTab] = useState<StageTab | null>(null);

  // Build file tree from graph
  const fileTree = useMemo(() => {
    if (!graph) return [];
    return buildFileTree(graph.nodes);
  }, [graph]);

  // 「环节」列表：把该阶段的模型/判据/场景/代码节点列出来，点一下就能看源码。
  const stageData = useMemo(() => {
    if (!graph || !stageTab) return null;
    const def = STAGE_TABS.find((t) => t.key === stageTab)!;
    const all = graph.nodes;
    const byLine = (a: GraphNode, b: GraphNode) =>
      (a.properties.startLine ?? 0) - (b.properties.startLine ?? 0) ||
      String(a.properties.name).localeCompare(String(b.properties.name));
    let items = all.filter((n) => def.labels.includes(n.label));
    if (stageTab === 'code') {
      // Only the trace's own artifacts and the functions they call — not every
      // Function in the repo (those belong to the full code graph view).
      const artifactIds = new Set(all.filter((n) => n.label === 'Artifact').map((n) => n.id));
      const calledFnIds = new Set(
        graph.relationships
          .filter((r) => r.type === 'CALLS' && artifactIds.has(r.sourceId))
          .map((r) => r.targetId),
      );
      items = all.filter(
        (n) => n.label === 'Artifact' || (n.label === 'Function' && calledFnIds.has(n.id)),
      );
    }
    if (stageTab === 'scenario') {
      items = [...items].sort(
        (a, b) =>
          String(a.properties.target ?? '').localeCompare(String(b.properties.target ?? '')) ||
          String(a.properties.name).localeCompare(String(b.properties.name)),
      );
    } else if (stageTab === 'code') {
      items = [...items].sort((a, b) =>
        a.label === b.label ? byLine(a, b) : a.label === 'Artifact' ? -1 : 1,
      );
    } else {
      items = [...items].sort(byLine);
    }
    const fileNode = all.find(
      (n) => n.label === 'File' && n.properties.filePath === def.filePath,
    );
    return { def, items, fileNode };
  }, [graph, stageTab]);

  // Auto-expand first level on initial load
  useEffect(() => {
    if (fileTree.length > 0 && expandedPaths.size === 0) {
      const firstLevel = new Set(fileTree.map((n) => n.path));
      setExpandedPaths(firstLevel);
    }
  }, [fileTree.length]); // Only run when tree first loads

  // Auto-expand to selected file when selectedNode changes (e.g., from graph click)
  useEffect(() => {
    const path = selectedNode?.properties?.filePath;
    if (!path) return;

    // Expand all parent folders leading to this file
    const parts = path.split('/').filter(Boolean);
    const pathsToExpand: string[] = [];
    let currentPath = '';

    // Build all parent paths (exclude the last part if it's a file)
    for (let i = 0; i < parts.length - 1; i++) {
      currentPath = currentPath ? `${currentPath}/${parts[i]}` : parts[i];
      pathsToExpand.push(currentPath);
    }

    if (pathsToExpand.length > 0) {
      setExpandedPaths((prev) => {
        const next = new Set(prev);
        pathsToExpand.forEach((p) => next.add(p));
        return next;
      });
    }
  }, [selectedNode?.id]); // Trigger when selected node changes

  const toggleExpanded = useCallback((path: string) => {
    setExpandedPaths((prev) => {
      const next = new Set(prev);
      if (next.has(path)) {
        next.delete(path);
      } else {
        next.add(path);
      }
      return next;
    });
  }, []);

  const handleNodeClick = useCallback(
    (treeNode: TreeNode) => {
      if (treeNode.graphNode) {
        // Only focus if selecting a different node
        const isSameNode = selectedNode?.id === treeNode.graphNode.id;
        setSelectedNode(treeNode.graphNode);
        openCodePanel();
        if (!isSameNode) {
          onFocusNode(treeNode.graphNode.id);
        }
      }
    },
    [setSelectedNode, openCodePanel, onFocusNode, selectedNode],
  );

  const openGraphNode = useCallback(
    (node: GraphNode) => {
      setSelectedNode(node);
      openCodePanel();
      onFocusNode(node.id);
    },
    [setSelectedNode, openCodePanel, onFocusNode],
  );

  const selectedPath = selectedNode?.properties.filePath || null;

  if (isCollapsed) {
    return (
      <div className="flex h-full w-12 flex-col items-center gap-2 border-r border-border-subtle bg-surface py-3">
        <button
          onClick={() => setIsCollapsed(false)}
          className="rounded p-2 text-text-secondary transition-colors hover:bg-hover hover:text-text-primary"
          title={t('graph:fileTree.expandPanel')}
        >
          <PanelLeft className="h-5 w-5" />
        </button>
        <div className="my-1 h-px w-6 bg-border-subtle" />
        <button
          onClick={() => {
            setIsCollapsed(false);
            setActiveTab('files');
          }}
          className={`rounded p-2 transition-colors ${activeTab === 'files' ? 'bg-accent/10 text-accent' : 'text-text-secondary hover:bg-hover hover:text-text-primary'}`}
          title={t('graph:fileTree.fileExplorer')}
        >
          <Folder className="h-5 w-5" />
        </button>
        <button
          onClick={() => {
            setIsCollapsed(false);
            setActiveTab('filters');
          }}
          className={`rounded p-2 transition-colors ${activeTab === 'filters' ? 'bg-accent/10 text-accent' : 'text-text-secondary hover:bg-hover hover:text-text-primary'}`}
          title={t('graph:fileTree.filters')}
        >
          <Filter className="h-5 w-5" />
        </button>
      </div>
    );
  }

  return (
    <div className="flex h-full w-[340px] animate-slide-in flex-col border-r border-border-subtle bg-surface">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border-subtle px-3 py-2">
        <div className="flex items-center gap-1">
          <button
            onClick={() => setActiveTab('files')}
            className={`rounded px-2 py-1 text-xs transition-colors ${
              activeTab === 'files'
                ? 'bg-accent/20 text-accent'
                : 'text-text-secondary hover:bg-hover hover:text-text-primary'
            }`}
          >
            {t('graph:fileTree.explorer')}
          </button>
          <button
            onClick={() => setActiveTab('filters')}
            className={`rounded px-2 py-1 text-xs transition-colors ${
              activeTab === 'filters'
                ? 'bg-accent/20 text-accent'
                : 'text-text-secondary hover:bg-hover hover:text-text-primary'
            }`}
          >
            {t('graph:fileTree.filters')}
          </button>
        </div>
        <button
          onClick={() => setIsCollapsed(true)}
          className="rounded p-1 text-text-muted transition-colors hover:bg-hover hover:text-text-primary"
          title={t('graph:fileTree.collapsePanel')}
        >
          <PanelLeftClose className="h-4 w-4" />
        </button>
      </div>

      {activeTab === 'files' && (
        <div className="flex flex-wrap items-center gap-1 border-b border-border-subtle px-2 py-1.5">
          {STAGE_TABS.map((st) => (
            <button
              key={st.key}
              onClick={() => setStageTab((prev) => (prev === st.key ? null : st.key))}
              title={st.hint}
              className={`rounded px-2 py-1 text-[11px] transition-colors ${
                stageTab === st.key
                  ? 'bg-accent/20 text-accent'
                  : 'text-text-secondary hover:bg-hover hover:text-text-primary'
              }`}
            >
              {st.label}
            </button>
          ))}
        </div>
      )}

      {activeTab === 'files' && stageTab && stageData && (
        <div className="scrollbar-thin flex min-h-0 flex-1 flex-col overflow-y-auto">
          <div className="flex items-center justify-between border-b border-border-subtle px-3 py-2">
            <div>
              <div className="text-[11px] font-semibold text-text-primary">{stageData.def.title}</div>
              <div className="text-[10px] text-text-muted">{stageData.def.hint}</div>
            </div>
            <button
              onClick={() => setStageTab(null)}
              className="shrink-0 rounded px-2 py-1 text-[11px] text-text-muted hover:bg-hover hover:text-text-primary"
            >
              返回文件树
            </button>
          </div>

          <div className="p-2">
            {stageData.fileNode && (
              <button
                onClick={() => openGraphNode(stageData.fileNode!)}
                className={`mb-2 flex w-full items-center gap-2 rounded border bg-elevated px-2.5 py-2 text-left transition-colors hover:border-accent/40 hover:bg-hover ${
                  selectedNode?.id === stageData.fileNode.id
                    ? 'border-accent/50 ring-1 ring-accent/30'
                    : 'border-border-subtle'
                }`}
              >
                <FileCode className="h-3.5 w-3.5 shrink-0 text-accent" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-mono text-[11px] text-text-primary">
                    {stageData.def.filePath}
                  </span>
                  <span className="text-[10px] text-text-muted">查看完整文件</span>
                </span>
              </button>
            )}

            <div className="mb-1 flex items-center gap-1 px-1 text-[10px] text-text-muted">
              <span>本环节节点</span>
              <span>·</span>
              <span>{stageData.items.length} 项</span>
              <span className="ml-auto">点击可查看源码</span>
            </div>

            <div className="flex flex-col gap-1">
              {stageData.items.map((node) => {
                const active = selectedNode?.id === node.id;
                const start = node.properties.startLine;
                const end = node.properties.endLine;
                return (
                  <button
                    key={node.id}
                    onClick={() => openGraphNode(node)}
                    className={`flex w-full items-center gap-2 rounded px-2 py-1.5 text-left text-[11px] transition-colors ${
                      active
                        ? 'bg-accent/15 text-accent'
                        : 'text-text-secondary hover:bg-hover hover:text-text-primary'
                    }`}
                  >
                    <span
                      className="h-1.5 w-1.5 shrink-0 rounded-full"
                      style={{ backgroundColor: NODE_COLORS[node.label] || '#9ca3af' }}
                    />
                    <span className="shrink-0 text-[10px] text-text-muted">
                      {STAGE_KIND_LABEL[node.label] ?? node.label}
                    </span>
                    <span className="min-w-0 flex-1 truncate font-mono">{node.properties.name}</span>
                    {typeof start === 'number' && (
                      <span className="shrink-0 font-mono text-[10px] text-text-muted">
                        L{start + 1}
                        {typeof end === 'number' && end !== start ? `–${end + 1}` : ''}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'files' && !stageTab && (
        <>
          {/* Search */}
          <div className="border-b border-border-subtle px-3 py-2">
            <div className="relative">
              <Search className="absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-text-muted" />
              <input
                type="text"
                placeholder={t('graph:fileTree.searchFiles')}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full rounded border border-border-subtle bg-elevated py-1.5 pr-3 pl-8 text-xs text-text-primary placeholder:text-text-muted focus:border-accent focus:outline-none"
              />
            </div>
          </div>

          {/* File tree */}
          <div className="scrollbar-thin flex-1 overflow-y-auto py-2">
            {fileTree.length === 0 ? (
              <div className="px-3 py-4 text-center text-xs text-text-muted">
                {t('graph:fileTree.noFilesLoaded')}
              </div>
            ) : (
              fileTree.map((node) => (
                <TreeItem
                  key={node.id}
                  node={node}
                  depth={0}
                  searchQuery={searchQuery}
                  onNodeClick={handleNodeClick}
                  expandedPaths={expandedPaths}
                  toggleExpanded={toggleExpanded}
                  selectedPath={selectedPath}
                />
              ))
            )}
          </div>
        </>
      )}

      {activeTab === 'filters' && (
        <div className="scrollbar-thin flex-1 overflow-y-auto p-3">
          <div className="mb-3">
            <h3 className="mb-2 text-xs font-medium tracking-wide text-text-secondary uppercase">
              {t('graph:fileTree.nodeTypes')}
            </h3>
            <p className="mb-3 text-[11px] text-text-muted">{t('graph:fileTree.nodeTypesDesc')}</p>
          </div>

          <div className="flex flex-col gap-1">
            {FILTERABLE_LABELS.map((label) => {
              const Icon = getNodeTypeIcon(label);
              const isVisible = visibleLabels.includes(label);

              return (
                <button
                  key={label}
                  onClick={() => toggleLabelVisibility(label)}
                  className={`flex items-center gap-2.5 rounded px-2 py-1.5 text-left transition-colors ${
                    isVisible
                      ? 'bg-elevated text-text-primary'
                      : 'text-text-muted hover:bg-hover hover:text-text-secondary'
                  } `}
                >
                  <div
                    className={`flex h-5 w-5 items-center justify-center rounded ${isVisible ? '' : 'opacity-40'}`}
                    style={{ backgroundColor: `${NODE_COLORS[label]}20` }}
                  >
                    <Icon className="h-3 w-3" style={{ color: NODE_COLORS[label] }} />
                  </div>
                  <span className="flex-1 text-xs">{label}</span>
                  <div
                    className={`h-2 w-2 rounded-full transition-colors ${isVisible ? 'bg-accent' : 'bg-border-subtle'}`}
                  />
                </button>
              );
            })}
          </div>

          {/* Edge Type Toggles */}
          <div className="mt-6 border-t border-border-subtle pt-4">
            <h3 className="mb-2 text-xs font-medium tracking-wide text-text-secondary uppercase">
              {t('graph:fileTree.edgeTypes')}
            </h3>
            <p className="mb-3 text-[11px] text-text-muted">{t('graph:fileTree.edgeTypesDesc')}</p>

            <div className="flex flex-col gap-1">
              {ALL_EDGE_TYPES.map((edgeType) => {
                const info = EDGE_INFO[edgeType];
                const isVisible = visibleEdgeTypes.includes(edgeType);

                return (
                  <button
                    key={edgeType}
                    onClick={() => toggleEdgeVisibility(edgeType)}
                    className={`flex items-center gap-2.5 rounded px-2 py-1.5 text-left transition-colors ${
                      isVisible
                        ? 'bg-elevated text-text-primary'
                        : 'text-text-muted hover:bg-hover hover:text-text-secondary'
                    } `}
                  >
                    <div
                      className={`h-1.5 w-6 rounded-full ${isVisible ? '' : 'opacity-40'}`}
                      style={{ backgroundColor: info.color }}
                    />
                    <span className="flex-1 text-xs">{info.label}</span>
                    <div
                      className={`h-2 w-2 rounded-full transition-colors ${isVisible ? 'bg-accent' : 'bg-border-subtle'}`}
                    />
                  </button>
                );
              })}
            </div>
          </div>

          {/* Depth Filter */}
          <div className="mt-6 border-t border-border-subtle pt-4">
            <h3 className="mb-2 text-xs font-medium tracking-wide text-text-secondary uppercase">
              <Target className="mr-1.5 inline h-3 w-3" />
              {t('graph:fileTree.focusDepth')}
            </h3>
            <p className="mb-3 text-[11px] text-text-muted">{t('graph:fileTree.focusDepthDesc')}</p>

            <div className="flex flex-wrap gap-1.5">
              {[
                { value: null, label: t('graph:fileTree.all') },
                { value: 1, label: t('graph:fileTree.hops', { count: 1 }) },
                { value: 2, label: t('graph:fileTree.hops', { count: 2 }) },
                { value: 3, label: t('graph:fileTree.hops', { count: 3 }) },
                { value: 5, label: t('graph:fileTree.hops', { count: 5 }) },
              ].map(({ value, label }) => (
                <button
                  key={label}
                  onClick={() => setDepthFilter(value)}
                  className={`rounded px-2 py-1 text-xs transition-colors ${
                    depthFilter === value
                      ? 'bg-accent text-white'
                      : 'bg-elevated text-text-secondary hover:bg-hover hover:text-text-primary'
                  } `}
                >
                  {label}
                </button>
              ))}
            </div>

            {depthFilter !== null && !selectedNode && (
              <p className="mt-2 text-[10px] text-amber-400">
                {t('graph:fileTree.selectNodeDepth')}
              </p>
            )}
          </div>

          {/* Legend */}
          <div className="mt-6 border-t border-border-subtle pt-4">
            <h3 className="mb-3 text-xs font-medium tracking-wide text-text-secondary uppercase">
              {t('graph:fileTree.colorLegend')}
            </h3>
            <div className="grid grid-cols-2 gap-2">
              {(
                [
                  'Folder',
                  'File',
                  'Class',
                  'Interface',
                  'Enum',
                  'Type',
                  'Function',
                  'Method',
                  'Variable',
                  'Decorator',
                ] as NodeLabel[]
              ).map((label) => (
                <div key={label} className="flex items-center gap-1.5">
                  <div
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: NODE_COLORS[label] }}
                  />
                  <span className="text-[10px] text-text-muted">{label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Stats footer */}
      {graph && (
        <div className="border-t border-border-subtle bg-elevated/50 px-3 py-2">
          <div className="flex items-center justify-between text-[10px] text-text-muted">
            <span>{t('common:counts.nodes', { count: graph.nodes.length })}</span>
            <span>{t('common:counts.edges', { count: graph.relationships.length })}</span>
          </div>
        </div>
      )}
    </div>
  );
};

/**
 * File-level data-flow view (ModelCoding overlay).
 *
 * One column per stage of the pipeline:
 *   SysML v2 model -> IR / oracles -> scenarios -> judge results
 *   -> trace / attribution -> trace_graph.json -> trace chain view.
 *
 * Every item is a real file path; clicking one opens it in the code inspector
 * (same as clicking a File node in the graph). Deliberately file-level only.
 */
import { Fragment } from 'react';
import { ArrowRight, GitBranch } from '@/lib/lucide-icons';
import { useAppState } from '../hooks/useAppState';

interface FlowFile {
  path: string;
  note: string;
}

interface FlowStage {
  id: string;
  badge: string;
  title: string;
  caption: string;
  color: string;
  files: FlowFile[];
}

interface FlowLink {
  tools: string[];
  note: string;
}

const STAGES: FlowStage[] = [
  {
    id: 'model',
    badge: '1',
    title: '输入 · SysML v2 模型',
    caption: '唯一权威源 · 文本模型',
    color: '#3b82f6',
    files: [{ path: 'model/RoomBooking.sysml', note: '5 需求 · 5 约束' }],
  },
  {
    id: 'build',
    badge: '2',
    title: '编译 · IR 与判据',
    caption: '固定规则确定性编译，不调大模型',
    color: '#10b981',
    files: [
      { path: 'out/ir/room_booking.ir.json', note: '中间表示（IR）' },
      { path: 'out/oracles/room_booking.py', note: '独立判据 oracle_R1–R5' },
    ],
  },
  {
    id: 'scenario',
    badge: '3',
    title: '场景 · 边界派生',
    caption: '从模型 / IR 派生边界场景',
    color: '#f43f5e',
    files: [{ path: 'out/scenarios/room_booking.json', note: '边界场景 ×11' }],
  },
  {
    id: 'judge',
    badge: '4',
    title: '判定 · 对照实现',
    caption: 'GOLDEN / V1–V4 × 弱 / 强测试集',
    color: '#a78bfa',
    files: [
      { path: 'out/judge/results.json', note: '逐项三值判定' },
      { path: 'out/judge/table3.md', note: '汇总表' },
      { path: 'out/judge/GOLDEN/impl.py', note: 'LLM 生成工件（被测）' },
    ],
  },
  {
    id: 'trace',
    badge: '5',
    title: '追踪 · 归因 · 增量',
    caption: '元素级登记表 + 失败归因 + 变更影响',
    color: '#f59e0b',
    files: [
      { path: 'out/trace_registry.json', note: '元素级追踪登记表' },
      { path: 'out/trace_e3a.json', note: '失败归因' },
      { path: 'out/trace_e3b.json', note: '变更影响' },
      { path: 'out/trace_e3b_new.json', note: '新增约束后的变更' },
    ],
  },
  {
    id: 'graph',
    badge: '6',
    title: '追溯图 → 界面',
    caption: '导出统一图，经 /api/graph 叠到追溯链',
    color: '#38bdf8',
    files: [{ path: 'out/trace_graph.json', note: '统一追溯图 · 29 节点 / 48 边' }],
  },
];

const LINKS: FlowLink[] = [
  { tools: ['tools/build_oracles.py'], note: '解析模型 · 编译判据' },
  { tools: ['tools/gen_scenarios.py'], note: '从 IR 生成场景' },
  { tools: ['tools/run_judges.py'], note: '判据 × 场景 × 工件' },
  { tools: ['tools/run_e3.py', 'tools/run_e3_new.py'], note: '失败归因 / 变更分析' },
  { tools: ['tools/trace_graph_export.py'], note: '汇总模型层 + 代码层' },
];

function FlowConnector({ link }: { link: FlowLink }) {
  return (
    <div className="flex w-[90px] shrink-0 flex-col items-center justify-center gap-0.5 px-1 text-center">
      {link.tools.map((tool) => (
        <div key={tool} className="break-all font-mono text-[9px] leading-tight text-accent">
          {tool}
        </div>
      ))}
      <div className="my-1 flex w-full items-center text-accent">
        <span className="h-px flex-1 bg-accent/50" />
        <ArrowRight className="h-3.5 w-3.5" />
      </div>
      <div className="text-[9px] leading-tight text-text-muted">{link.note}</div>
    </div>
  );
}

export function FileFlowView({ onOpenTrace }: { onOpenTrace: () => void }) {
  const { graph, setSelectedNode, openCodePanel } = useAppState();

  const openFile = (path: string) => {
    const node = graph?.nodes.find(
      (n) => n.label === 'File' && n.properties?.filePath === path,
    );
    if (!node) return;
    setSelectedNode(node);
    openCodePanel();
  };

  return (
    <div className="absolute inset-0 z-10 flex flex-col overflow-y-auto bg-void">
      <div className="mx-auto flex w-full max-w-[1700px] flex-1 flex-col px-4 pb-3 pt-20">
        <div className="mb-3 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-text-primary">
            <GitBranch className="h-4 w-4 text-accent" />
            文件流：从 SysML v2 模型到「追溯链」
          </h2>
          <span className="text-[11px] text-text-muted">
            按 tools/run_pipeline.py 的顺序，看每一步读什么、写什么（精确到文件）；点文件名打开源码
          </span>
        </div>

        <div className="flex min-h-0 flex-1 items-stretch overflow-x-auto">
          {STAGES.map((stage, i) => (
            <Fragment key={stage.id}>
              <section
                className="flex min-w-[170px] flex-1 flex-col rounded-xl border bg-elevated/60 p-3"
                style={{ borderColor: `${stage.color}55` }}
              >
                <div className="flex items-center gap-2">
                  <span
                    className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] font-bold"
                    style={{ backgroundColor: `${stage.color}22`, color: stage.color }}
                  >
                    {stage.badge}
                  </span>
                  <h3 className="text-[11px] font-semibold leading-tight text-text-primary">
                    {stage.title}
                  </h3>
                </div>
                <p className="mb-2 mt-1 text-[10px] leading-snug text-text-muted">
                  {stage.caption}
                </p>

                <div className="space-y-1.5">
                  {stage.files.map((file) => (
                    <button
                      key={file.path}
                      type="button"
                      onClick={() => openFile(file.path)}
                      title={`在代码面板打开 ${file.path}`}
                      className="group block w-full rounded-md border border-border-subtle bg-elevated px-2 py-1.5 text-left transition-colors hover:border-accent/60 hover:bg-hover"
                    >
                      <span className="block break-all font-mono text-[10px] leading-snug">
                        <span className="text-text-muted">
                          {file.path.slice(0, file.path.lastIndexOf('/') + 1)}
                        </span>
                        <span className="text-text-primary group-hover:text-accent">
                          {file.path.slice(file.path.lastIndexOf('/') + 1)}
                        </span>
                      </span>
                      <span className="block text-[10px] leading-snug text-text-muted">{file.note}</span>
                    </button>
                  ))}
                </div>

                {stage.id === 'graph' && (
                  <button
                    type="button"
                    onClick={onOpenTrace}
                    className="mt-auto flex items-center justify-center gap-1 rounded-md border border-accent/40 bg-accent/15 px-2 py-1.5 pt-1.5 text-[11px] font-medium text-accent transition-colors hover:bg-accent/25"
                  >
                    打开「追溯链」
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                )}
              </section>
              {i < LINKS.length && <FlowConnector link={LINKS[i]} />}
            </Fragment>
          ))}
        </div>

        <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-text-muted">
          <span>
            完整入口：{' '}
            <code className="font-mono text-text-secondary">python tools/run_pipeline.py</code>
          </span>
          <span>
            另有 <code className="font-mono text-text-secondary">tools/selftest_oracles.py</code>{' '}
            做判据自检
          </span>
          <span>数字以仓库当前 out/ 为准 · 文件级，不展开到函数</span>
        </div>
      </div>
    </div>
  );
}

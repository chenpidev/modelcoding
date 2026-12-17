/**
 * 「演示流」: interactive, click-through walkthrough (ModelCoding overlay).
 *
 * Starts with ONLY the SysML v2 model. Each click on 「下一步」 reveals the next
 * stage of the pipeline, following one requirement (R1_Duration) end to end:
 * model -> oracle -> scenario data -> judging -> trace registry -> trace_graph.
 */
import { Fragment, useState } from 'react';
import { ArrowRight, RotateCcw, Sparkles } from '@/lib/lucide-icons';

const STEPS = [
  { tab: 'SysML v2 模型', hint: '唯一的输入' },
  { tab: '编译 · 判据', hint: '约束 → oracle' },
  { tab: '场景 · 测试数据', hint: '边界枚举' },
  { tab: '判定 · 跑实现', hint: '期望 vs 实际' },
  { tab: '追踪 · 归因', hint: '登记表' },
  { tab: '追溯图 → 界面', hint: 'trace_graph.json' },
];

function CodeBlock({ title, code }: { title?: string; code: string }) {
  return (
    <div className="overflow-hidden rounded-lg border border-border-subtle bg-void/70">
      {title && (
        <div className="border-b border-border-subtle px-3 py-1.5 font-mono text-[10px] text-text-muted">
          {title}
        </div>
      )}
      <pre className="overflow-x-auto p-3 text-[11px] leading-relaxed text-text-primary">
        <code>{code}</code>
      </pre>
    </div>
  );
}

function StepModel() {
  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-text-secondary">
        整个项目只有这一个源头：<code className="font-mono text-text-primary">model/RoomBooking.sysml</code>。
        它定义了 5 个需求和 5 条约束，每个需求用 <code className="font-mono">require constraint</code> 指向自己的约束。
        拿其中一个来跟着看：
      </p>
      <CodeBlock
        title="model/RoomBooking.sysml · requirement"
        code={`requirement def R1_Duration {
    doc /* A booking must fit within the room's opening hours. */
    subject svc : BookingService;
    in r : Room;
    in s : Slot;
    assume  constraint { r.openMin < r.closeMin }
    require constraint { WithinOpenHours(r, s) }
}`}
      />
      <CodeBlock
        title="model/RoomBooking.sysml · constraint"
        code={`constraint def WithinOpenHours {
    in room : Room;
    in s    : Slot;
    room.openMin <= s.startMin and s.endMin <= room.closeMin
}`}
      />
      <p className="text-xs text-text-muted">
        此刻手里只有这些文字——下面每一步，都是程序从这份模型里算出来的。
      </p>
    </div>
  );
}

function StepCompile() {
  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-text-secondary">
        <code className="font-mono text-text-primary">tools/build_oracles.py</code> 解析这份模型，写出{' '}
        <code className="font-mono">out/ir/room_booking.ir.json</code>（中间表示）和{' '}
        <code className="font-mono">out/oracles/room_booking.py</code>（5 个独立判据函数）。
        判据只按固定规则编译，<span className="text-text-primary">不调大模型</span>。
      </p>
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className="rounded-md border border-amber-500/40 bg-amber-500/10 px-2 py-1 font-mono text-amber-300">
          WithinOpenHours
        </span>
        <ArrowRight className="h-3.5 w-3.5 text-text-muted" />
        <span className="rounded-md border border-emerald-500/40 bg-emerald-500/10 px-2 py-1 font-mono text-emerald-300">
          oracle_R1_Duration
        </span>
        <span className="text-text-muted">← 一个约束，编译成一个纯 Boolean 函数</span>
      </div>
      <CodeBlock
        title="out/oracles/room_booking.py"
        code={`def oracle_R1_Duration(room, s):
    """R1_Duration ← WithinOpenHours  [RoomBooking::R1_Duration]"""
    return room.openMin <= s.startMin and s.endMin <= room.closeMin`}
      />
      <p className="text-xs text-text-muted">
        每个判据都带着自己的模型元素编号——失败时才对得回需求。
      </p>
    </div>
  );
}

function StepScenario() {
  const rows = [
    ['R1_Duration_at_open', 'book(R1, 480, 540)', '<= 下界取等'],
    ['R1_Duration_below_open', 'book(R1, 479, 539)', '<= 下界减 1'],
    ['R1_Duration_at_close', 'book(R1, 1020, 1080)', '<= 上界取等'],
    ['R1_Duration_above_close', 'book(R1, 1020, 1081)', '<= 上界加 1'],
  ];
  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-text-secondary">
        <code className="font-mono text-text-primary">tools/gen_scenarios.py</code> 对约束做算子枚举，得到 11
        条场景，存进 <code className="font-mono">out/scenarios/room_booking.json</code>。R1 这条约束枚举出 4 条：
      </p>
      <div className="overflow-hidden rounded-lg border border-border-subtle">
        <table className="w-full text-left text-[11px]">
          <thead className="bg-elevated text-text-muted">
            <tr>
              <th className="px-3 py-1.5 font-medium">场景</th>
              <th className="px-3 py-1.5 font-medium">ops（测试数据）</th>
              <th className="px-3 py-1.5 font-medium">derived_from</th>
            </tr>
          </thead>
          <tbody className="font-mono text-text-primary">
            {rows.map(([id, ops, from]) => (
              <tr key={id} className="border-t border-border-subtle">
                <td className="px-3 py-1.5">{id}</td>
                <td className="px-3 py-1.5">{ops}</td>
                <td className="px-3 py-1.5 font-sans text-text-secondary">{from}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-text-muted">
        注意：场景只有「target + ops」——<span className="text-text-secondary">它是数据，不是判断逻辑；</span>
        下一步会把它喂给判据。
      </p>
    </div>
  );
}

function StepJudge() {
  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-text-secondary">
        <code className="font-mono text-text-primary">tools/run_judges.py</code> 逐条场景执行{' '}
        <code className="font-mono">ops</code>：调被测实现 <code className="font-mono">book_room</code> → 用
        oracle 算出「该接受 / 该拒绝」→ 和实际结果比较。<span className="text-text-primary">场景数据的用处就在这里。</span>
      </p>
      <CodeBlock
        title="一个真实的失败（V1 缺陷版）"
        code={`场景  R1_Duration_at_open
ops   book(R1, 480, 540)
判据  期望接受 = True
实际  V1 返回 False
结论  决策不一致（误拒） → 归因 RoomBooking::R1_Duration`}
      />
      <p className="text-xs leading-relaxed text-text-muted">
        全部结果在 <code className="font-mono">out/judge/results.json</code>：GOLDEN 0 失败，V1–V4 各被检出。
        11 条场景对 5 条判据的触发次数 4 / 2 / 2 / 1 / 2；没被任何场景触发的判据记 Undecidable。
      </p>
    </div>
  );
}

function StepTrace() {
  const fields = [
    ['约束', 'WithinOpenHours'],
    ['判据', 'oracle_R1_Duration'],
    ['工件', 'book_room'],
    ['场景', '4 条'],
  ];
  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-text-secondary">
        <code className="font-mono text-text-primary">tools/run_e3.py</code> 把这些对上号，记进{' '}
        <code className="font-mono">out/trace_registry.json</code>。失败时按「场景 → 元素」直接查表定位：
        <span className="text-text-primary">元素级归因 4/4、工件级 4/4</span>。
      </p>
      <div className="rounded-lg border border-border-subtle bg-void/50 p-4">
        <div className="mb-2 font-mono text-sm text-text-primary">RoomBooking::R1_Duration</div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {fields.map(([k, v]) => (
            <div key={k} className="rounded-md border border-border-subtle bg-elevated px-2 py-1.5">
              <div className="text-[10px] text-text-muted">{k}</div>
              <div className="font-mono text-[11px] text-text-primary">{v}</div>
            </div>
          ))}
        </div>
      </div>
      <p className="text-xs text-text-muted">
        变更也落在同一张表上：新增约束 R6 后，判据 5→6、场景 11→13（
        <code className="font-mono">out/trace_e3b*.json</code>）。
      </p>
    </div>
  );
}

function StepGraph({ onOpenTrace }: { onOpenTrace: () => void }) {
  const stats = ['5 需求', '5 约束', '11 场景', '5 判据', '2 工件', '1 调用函数'];
  return (
    <div className="space-y-3">
      <p className="text-sm leading-relaxed text-text-secondary">
        <code className="font-mono text-text-primary">tools/trace_graph_export.py</code> 把前面所有关系汇总成{' '}
        <code className="font-mono">out/trace_graph.json</code>：<b>29 个节点 / 48 条边</b>。
        界面的 <code className="font-mono">model-layer.ts</code> 把它叠到 <code className="font-mono">/api/graph</code>，
        就是「追溯链」——每个节点都能点开对应源码。
      </p>
      <div className="flex flex-wrap gap-1.5">
        {stats.map((s) => (
          <span
            key={s}
            className="rounded-full border border-border-subtle bg-elevated px-2.5 py-1 text-[11px] text-text-secondary"
          >
            {s}
          </span>
        ))}
      </div>
      <p className="text-xs text-text-muted">
        走完了：一份 <code className="font-mono">.sysml</code> → 判据 → 场景 → 判定 → 追踪 → 交互式追溯链。
        想对照文件，就切到「文件流」。
      </p>
      <button
        type="button"
        onClick={onOpenTrace}
        className="flex items-center gap-1 rounded-md border border-accent/40 bg-accent/15 px-3 py-1.5 text-xs font-medium text-accent transition-colors hover:bg-accent/25"
      >
        打开「追溯链」
        <ArrowRight className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}

export function DemoFlowView({ onOpenTrace }: { onOpenTrace: () => void }) {
  const [step, setStep] = useState(0);
  const last = STEPS.length - 1;

  return (
    <div className="absolute inset-0 z-10 flex flex-col overflow-y-auto bg-void">
      <div className="mx-auto flex w-full max-w-[1250px] flex-1 flex-col px-5 pb-4 pt-20">
        <div className="mb-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-text-primary">
            <Sparkles className="h-4 w-4 text-accent" />
            演示流：跟着 R1_Duration 走一遍
          </h2>
          <span className="text-[11px] text-text-muted">
            从一份 SysML v2 模型开始，点「下一步」一步步看数据怎么变成判据、场景、判定和追溯图
          </span>
        </div>

        {/* Step rail — only the steps revealed so far are shown. */}
        <div className="flex flex-wrap items-center gap-1.5">
          {STEPS.slice(0, step + 1).map((s, i) => (
            <Fragment key={s.tab}>
              <button
                type="button"
                onClick={() => setStep(i)}
                className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] transition-colors ${
                  i === step
                    ? 'border-accent/50 bg-accent/20 text-text-primary'
                    : 'border-border-subtle bg-elevated text-text-secondary hover:border-accent/40'
                }`}
                title={s.hint}
              >
                <span
                  className={`flex h-4 w-4 items-center justify-center rounded-full text-[9px] font-bold ${
                    i === step ? 'bg-accent text-white' : 'bg-elevated text-text-muted'
                  }`}
                >
                  {i + 1}
                </span>
                {s.tab}
              </button>
              {i < step && <ArrowRight className="h-3 w-3 shrink-0 text-text-muted" />}
            </Fragment>
          ))}
          {step < last && (
            <span className="ml-1 text-[11px] text-text-muted">
              …还有 {last - step} 步，点「下一步」继续
            </span>
          )}
        </div>

        <div
          key={step}
          className="mt-4 flex-1 overflow-y-auto rounded-2xl border border-border-subtle bg-elevated/60 p-5"
        >
          {step === 0 && <StepModel />}
          {step === 1 && <StepCompile />}
          {step === 2 && <StepScenario />}
          {step === 3 && <StepJudge />}
          {step === 4 && <StepTrace />}
          {step === 5 && <StepGraph onOpenTrace={onOpenTrace} />}
        </div>

        <div className="mt-3 flex items-center justify-between">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            className="rounded-md border border-border-subtle bg-elevated px-3 py-1.5 text-xs text-text-secondary transition-colors hover:border-accent/40 hover:text-text-primary disabled:cursor-not-allowed disabled:opacity-30"
          >
            ← 上一步
          </button>
          <span className="text-[11px] text-text-muted">
            第 {step + 1} / {STEPS.length} 步
          </span>
          {step < last ? (
            <button
              type="button"
              onClick={() => setStep((s) => Math.min(last, s + 1))}
              className="flex items-center gap-1 rounded-md border border-accent/40 bg-accent/20 px-4 py-1.5 text-xs font-medium text-accent transition-colors hover:bg-accent/30"
            >
              下一步
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setStep(0)}
              className="flex items-center gap-1 rounded-md border border-border-subtle bg-elevated px-3 py-1.5 text-xs text-text-secondary transition-colors hover:border-accent/40 hover:text-text-primary"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              从第 1 步重来
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

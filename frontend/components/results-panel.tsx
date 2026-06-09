'use client';

import { GenerateResponse } from '@/services/api';

type ResultsPanelProps = {
  isLoading: boolean;
  result: GenerateResponse | null;
};

function ListChips({ values }: { values: string[] }) {
  if (!values.length) {
    return <p className="text-sm text-ink/60">None detected</p>;
  }

  return (
    <div className="flex flex-wrap gap-2">
      {values.map((value) => (
        <span key={value} className="rounded-full bg-sky/30 px-3 py-1 text-xs text-ink">
          {value}
        </span>
      ))}
    </div>
  );
}

function formatExample(value: Record<string, unknown>) {
  const entries = Object.entries(value);

  if (!entries.length) {
    return 'None';
  }

  return entries
    .map(([key, item]) => `${key}: ${typeof item === 'string' ? JSON.stringify(item) : String(item)}`)
    .join('\n');
}

function caseTone(type: string) {
  if (type === 'happy') {
    return 'border-moss/45 bg-moss/5';
  }
  if (type === 'negative' || type === 'error') {
    return 'border-ember/45 bg-ember/5';
  }
  if (type === 'boundary') {
    return 'border-sky/55 bg-sky/10';
  }
  return 'border-ink/15 bg-white';
}

export function ResultsPanel({ isLoading, result }: ResultsPanelProps) {
  return (
    <section
      className="panel animate-riseIn rounded-2xl p-5 shadow-panel xl:flex xl:min-h-0 xl:flex-col xl:overflow-hidden"
      style={{ animationDelay: '120ms' }}
    >
      <h2 className="mb-4 text-[1.1667rem] font-semibold">Generated Output</h2>

      {isLoading ? (
        <p className="text-sm text-ink/70">Agents are running: analysis -&gt; test cases -&gt; writer -&gt; assertions...</p>
      ) : null}

      {!isLoading && !result ? (
        <p className="text-sm text-ink/70">Run a generation to view analysis, test cases, and test file output.</p>
      ) : null}

      {result ? (
        <div className="space-y-5 xl:min-h-0 xl:flex-1 xl:overflow-auto xl:pr-1">
          <div className="rounded-xl border border-ink/10 bg-white/70 p-4">
            <p className="mb-2 text-xs uppercase tracking-wide text-ink/55">Request Metadata</p>
            <p className="text-sm text-ink/80">Request ID: {result.requestId}</p>
            <p className="text-sm text-ink/80">Duration: {result.durationMs} ms</p>
          </div>

          <div className="rounded-xl border border-ink/10 bg-white/70 p-4">
            <p className="mb-2 text-xs uppercase tracking-wide text-ink/55">Analysis</p>
            <p className="mb-1 text-sm font-medium text-ink">Functions</p>
            <ListChips values={result.analysis.functions} />
            <p className="mb-1 mt-3 text-sm font-medium text-ink">Classes</p>
            <ListChips values={result.analysis.classes} />
            <p className="mb-1 mt-3 text-sm font-medium text-ink">Parameters</p>
            <ListChips values={result.analysis.parameters} />
          </div>

          <div className="rounded-xl border border-ink/10 bg-white/70 p-4">
            <div className="mb-3 flex items-center justify-between gap-3">
              <p className="text-xs uppercase tracking-[0.22em] text-ink/55">Test Cases</p>
              <p className="rounded-full bg-ember/10 px-3 py-1 text-[11px] font-semibold uppercase tracking-wide text-ember">
                {result.testCases.length} examples
              </p>
            </div>
            <div className="space-y-2">
              {result.testCases.map((item) => (
                <div
                  key={item.name}
                  className={`rounded-xl border-2 p-4 shadow-[0_3px_10px_rgba(14,26,36,0.08)] ${caseTone(item.type)}`}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-base font-semibold text-ink md:text-[17px]">{item.name}</p>
                    <span className="rounded-full bg-ink/10 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide text-ink">
                      {item.type}
                    </span>
                  </div>
                  <div className="mt-3 grid gap-3 text-sm text-ink/80 md:grid-cols-2">
                    <div className="rounded-lg border border-ink/10 bg-sand/55 p-3">
                      <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/55">Input example</p>
                      <pre className="whitespace-pre-wrap font-mono text-[13px] leading-relaxed text-ink">{formatExample(item.input)}</pre>
                    </div>
                    <div className="rounded-lg border border-ink/10 bg-sand/55 p-3">
                      <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/55">Expected result</p>
                      <pre className="whitespace-pre-wrap font-mono text-[13px] leading-relaxed text-ink">{formatExample(item.expected)}</pre>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-ink/10 bg-ink p-4 text-sand">
            <p className="mb-2 text-xs uppercase tracking-wide text-sand/70">Generated Tests</p>
            <pre className="max-h-[340px] overflow-auto whitespace-pre-wrap text-xs leading-relaxed">
              {result.generatedTests}
            </pre>
          </div>
        </div>
      ) : null}
    </section>
  );
}
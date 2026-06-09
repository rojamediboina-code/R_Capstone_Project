'use client';

import { ChangeEvent, DragEvent, FormEvent, useRef, useState } from 'react';

import { useGenerateTests } from '@/hooks/useGenerateTests';
import { Framework } from '@/services/api';

import { ResultsPanel } from './results-panel';

const SAMPLE_CODE = `def add(a, b):\n    if a is None or b is None:\n        raise ValueError('inputs must be numbers')\n    return a + b\n`;
const MAX_FILE_BYTES = 500_000;

function downloadFile(content: string, fileName: string) {
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = fileName;
  anchor.click();
  URL.revokeObjectURL(url);
}

function sectionHeader(index: number, fileName: string, framework: Framework): string {
  const marker = framework === 'jest' ? '//' : '#';
  return `${marker} ---- FILE ${index}: ${fileName} ----`;
}

export function GeneratorForm() {
  const [framework, setFramework] = useState<Framework>('pytest');
  const [code, setCode] = useState<string>(SAMPLE_CODE);
  const [selectedFileNames, setSelectedFileNames] = useState<string[]>([]);
  const [fileError, setFileError] = useState<string>('');
  const [isDragActive, setIsDragActive] = useState<boolean>(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const mutation = useGenerateTests();

  const applySelectedFiles = async (files: File[]) => {
    if (!files.length) {
      return;
    }

    const oversizedFile = files.find((file) => file.size > MAX_FILE_BYTES);
    if (oversizedFile) {
      setFileError(`File ${oversizedFile.name} is too large. Please keep each file smaller than 500KB.`);
      setSelectedFileNames([]);
      return;
    }

    try {
      const parsedFiles = await Promise.all(
        files.map(async (file) => ({
          name: file.name,
          content: (await file.text()).trim(),
        }))
      );
      const emptyFile = parsedFiles.find((file) => !file.content);
      if (emptyFile) {
        setFileError(`File ${emptyFile.name} is empty.`);
        setSelectedFileNames([]);
        return;
      }

      const combinedSource = parsedFiles
        .map((file, index) => `${sectionHeader(index + 1, file.name, framework)}\n${file.content}`)
        .join('\n\n');

      setCode(combinedSource);
      setSelectedFileNames(parsedFiles.map((file) => file.name));
      setFileError('');
    } catch {
      setFileError('Could not read one or more selected files. Please try again.');
      setSelectedFileNames([]);
    }
  };

  const onFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files ?? []);
    if (!files.length) {
      return;
    }

    await applySelectedFiles(files);
    event.target.value = '';
  };

  const onDragOver = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragActive(true);
  };

  const onDragLeave = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragActive(false);
  };

  const onDrop = async (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragActive(false);
    const files = Array.from(event.dataTransfer.files ?? []);
    if (!files.length) {
      return;
    }
    await applySelectedFiles(files);
  };

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!code.trim()) {
      setFileError('Please paste code or upload a source file.');
      return;
    }
    mutation.mutate({ code, framework });
  };

  const generated = mutation.data?.generatedTests;
  const outputName = framework === 'pytest' ? 'test_generated.py' : 'generated.test.js';

  return (
    <>
      <form onSubmit={onSubmit} className="panel animate-riseIn rounded-2xl p-5 shadow-panel xl:overflow-auto">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-[1.1667rem] font-semibold">Input Source</h2>
          <div className="flex items-center gap-2">
            <input
              ref={fileInputRef}
              id="source-file"
              type="file"
              className="hidden"
              aria-label="Attach source code files"
              title="Attach source code files"
              accept=".py,.js,.ts,.jsx,.tsx,.java,.cs,.go,.rb,.php,.swift,.kt,.cpp,.c,.h,.hpp,.m,.scala,.rs,.txt"
              multiple
              onChange={onFileChange}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="rounded-md border border-ink/25 bg-white px-3 py-2 text-sm font-medium text-ink transition hover:bg-sand/60"
            >
              Attach File(s)
            </button>
            <label htmlFor="framework" className="sr-only">
              Test framework
            </label>
            <select
              id="framework"
              className="rounded-md border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
              value={framework}
              onChange={(e) => setFramework(e.target.value as Framework)}
            >
              <option value="pytest">PyTest</option>
              <option value="jest">Jest</option>
            </select>
          </div>
        </div>

        <textarea
          value={code}
          onChange={(e) => {
            setCode(e.target.value);
            if (fileError) {
              setFileError('');
            }
          }}
          className="h-[clamp(220px,36vh,420px)] min-h-[220px] w-full rounded-xl border border-ink/15 bg-white/90 p-4 text-sm leading-relaxed text-ink outline-none ring-0 transition focus:border-ember"
          placeholder="Paste a Python or JavaScript function/class..."
        />

        <div
          className={`mt-3 rounded-xl border border-dashed p-3 transition ${
            isDragActive ? 'border-ember bg-ember/5' : 'border-ink/20 bg-white/70'
          }`}
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onDrop={onDrop}
        >
          <p className="mb-2 text-xs text-ink/70">Drop one or more source files here, or use Attach File(s) above.</p>
          <div className="flex flex-wrap items-center gap-3">
            {selectedFileNames.length ? (
              <p className="text-xs text-ink/80">
                Attached: {selectedFileNames.slice(0, 3).join(', ')}
                {selectedFileNames.length > 3 ? ` (+${selectedFileNames.length - 3} more)` : ''}
              </p>
            ) : null}
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-3">
          <button
            type="submit"
            disabled={mutation.isPending}
            className="rounded-md bg-ink px-4 py-2 text-sm font-medium text-sand transition hover:bg-ink/90 disabled:opacity-60"
          >
            {mutation.isPending ? 'Generating...' : 'Generate Tests'}
          </button>

          <button
            type="button"
            disabled={!generated}
            onClick={() => generated && downloadFile(generated, outputName)}
            className="rounded-md bg-moss px-4 py-2 text-sm font-medium text-white transition hover:bg-moss/90 disabled:opacity-50"
          >
            Download
          </button>
        </div>

        {mutation.error ? (
          <p className="mt-3 rounded-md bg-ember/10 p-3 text-sm text-ember">
            {(mutation.error as Error).message}
          </p>
        ) : null}

        {fileError ? <p className="mt-3 rounded-md bg-ember/10 p-3 text-sm text-ember">{fileError}</p> : null}
      </form>

      <ResultsPanel
        isLoading={mutation.isPending}
        result={mutation.data ?? null}
      />
    </>
  );
}
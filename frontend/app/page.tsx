import { FlaskConical, Rocket } from 'lucide-react';
import Image from 'next/image';

import { GeneratorForm } from '@/components/generator-form';
import amzurLogo from '../Amzur-Logo.png';

export default function HomePage() {
  return (
    <main className="min-h-screen pb-6 pt-6">
      <section className="mx-auto flex w-full max-w-[1600px] flex-col gap-4 px-4 md:px-6 xl:h-[calc(100vh-3rem)]">
        <header className="panel animate-riseIn rounded-2xl p-5 shadow-panel">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between lg:gap-6">
            <div className="min-w-0 flex-1">
              <div className="mb-4 flex flex-wrap items-center gap-3">
                <span className="inline-flex items-center gap-2 rounded-full bg-ink px-3 py-1 text-xs uppercase tracking-wide text-sand">
                  <FlaskConical size={14} />
                  Multi-Agent Test Generation
                </span>
                <span className="inline-flex items-center gap-2 rounded-full bg-ember px-3 py-1 text-xs uppercase tracking-wide text-white">
                  <Rocket size={14} />
                  Spec-Driven MVP
                </span>
              </div>

              <h1 className="text-[1.7917rem] font-bold text-ink md:text-[2.1667rem]">Capstone Project - Unit Test Creator Agent</h1>
              <p className="mt-3 italic text-sm leading-relaxed text-ink/75 md:text-base">
                Paste a function or class, choose PyTest or Jest, and generate executable tests with happy-path,
                edge-case, and negative scenarios orchestrated through analysis, case generation, writing, and
                assertion agents.
              </p>
            </div>

            <div className="mx-auto w-full max-w-[320px] lg:mx-0 lg:w-[320px] lg:shrink-0">
              <Image
                src={amzurLogo}
                alt="Amzur logo"
                width={640}
                height={216}
                className="h-auto w-full rounded-lg object-contain"
                priority
              />
            </div>
          </div>
        </header>

        <div className="grid gap-4 xl:min-h-0 xl:flex-1 xl:grid-cols-[minmax(360px,1fr)_minmax(460px,1.25fr)]">
          <GeneratorForm />
        </div>
      </section>
    </main>
  );
}
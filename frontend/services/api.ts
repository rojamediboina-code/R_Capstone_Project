export type Framework = 'pytest' | 'jest';

export type AnalysisPayload = {
  functions: string[];
  classes: string[];
  parameters: string[];
  returnType: string;
  exceptions: string[];
  dependencies: string[];
};

export type TestCasePayload = {
  name: string;
  type: string;
  input: Record<string, unknown>;
  expected: Record<string, unknown>;
};

export type GenerateResponse = {
  success: boolean;
  requestId: string;
  analysis: AnalysisPayload;
  testCases: TestCasePayload[];
  generatedTests: string;
  durationMs: number;
};

export type ErrorResponse = {
  success: false;
  requestId: string;
  error: {
    code: string;
    message: string;
  };
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

export async function generateTests(input: {
  code: string;
  framework: Framework;
}): Promise<GenerateResponse> {
  const response = await fetch(`${API_BASE_URL}/api/generate-tests`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(input)
  });

  const payload = (await response.json()) as GenerateResponse | ErrorResponse;

  if (!response.ok) {
    const message = 'error' in payload ? payload.error.message : 'Request failed.';
    throw new Error(message);
  }

  return payload as GenerateResponse;
}
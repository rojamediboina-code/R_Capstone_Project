'use client';

import { useMutation } from '@tanstack/react-query';

import { Framework, generateTests } from '@/services/api';

export function useGenerateTests() {
  return useMutation({
    mutationFn: async (payload: { code: string; framework: Framework }) => {
      return generateTests(payload);
    }
  });
}
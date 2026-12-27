import { defineConfig } from '@playwright/test';
import base from './playwright.config';

// `pnpm docs:screenshots` writes the guides' pictures to docs/app/images/. Not part of `pnpm test`.
export default defineConfig({
  ...base,
  testDir: 'docs-screenshots',
  use: { ...base.use, viewport: { width: 1280, height: 800 } },
  projects: undefined
});

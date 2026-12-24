import {defineConfig} from '@playwright/test';
export default defineConfig({
  testDir:'tests',
  timeout:45000,
  workers:1,
  use:{baseURL:process.env.TEST_FRONTEND_URL || 'http://localhost:5173',channel:process.env.PLAYWRIGHT_CHANNEL || 'chrome',headless:true},
  webServer:process.env.EXTERNAL_TEST_SERVERS ? undefined : [
    {command:'python -m uvicorn app.main:factory --factory --host 127.0.0.1 --port 8000',cwd:'../backend',url:'http://127.0.0.1:8000/api/health',reuseExistingServer:false},
    {command:'node node_modules/vite/bin/vite.js preview --host localhost --port 5173 --strictPort',url:'http://localhost:5173',reuseExistingServer:false}
  ]
});

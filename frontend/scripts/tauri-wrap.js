#!/usr/bin/env node
/**
 * Windows: 调用 tauri-build.ps1（自动加入 MinGW/windres 到 PATH）
 * macOS/Linux: 直接调用 npx tauri
 */
import { spawnSync } from 'child_process';
import { fileURLToPath } from 'url';
import path from 'path';

const isWin = process.platform === 'win32';
const args = process.argv.slice(2);
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');

if (isWin) {
  const ps1 = path.join(path.dirname(fileURLToPath(import.meta.url)), 'tauri-build.ps1');
  const result = spawnSync('powershell', ['-ExecutionPolicy', 'Bypass', '-File', ps1, ...args], {
    stdio: 'inherit',
    cwd: root,
  });
  process.exit(result.status ?? 1);
} else {
  const result = spawnSync('npx', ['tauri', ...args], {
    stdio: 'inherit',
    cwd: root,
    shell: true,
  });
  process.exit(result.status ?? 1);
}

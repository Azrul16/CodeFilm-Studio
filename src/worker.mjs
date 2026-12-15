import { renderWorker } from './render.mjs';
try {
  await renderWorker(process.argv[2], Number(process.argv[3]), Number(process.argv[4]), Number(process.argv[5]), message => { if (process.connected) process.send(message); });
  if (process.connected) process.disconnect();
} catch (error) { console.error(error.stack); process.exitCode = 1; if (process.connected) process.disconnect(); }

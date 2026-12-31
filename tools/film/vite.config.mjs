import base from './vite.config.ts'; import { mergeConfig } from 'vite';
const b = typeof base === 'function' ? base({ mode: 'development', command: 'serve' }) : base; export default mergeConfig(b, { server: { hmr: false, watch: null, fs: { strict: false } } });

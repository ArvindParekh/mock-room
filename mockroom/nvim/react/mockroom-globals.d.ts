// What the Mock Room preview puts in scope, so the TypeScript server in their Neovim doesn't flag every JSX tag and
// hook as undefined. The preview really provides these; this file only describes them.
declare const React: any;
declare const ReactDOM: any;
declare function useState<T = any>(initial?: T | (() => T)): [T, (next: T | ((prev: T) => T)) => void];
declare function useEffect(effect: () => void | (() => void), deps?: readonly any[]): void;
declare function useMemo<T>(factory: () => T, deps: readonly any[]): T;
declare function useCallback<T extends (...args: any[]) => any>(fn: T, deps: readonly any[]): T;
declare function useRef<T = any>(initial?: T): { current: T };
declare function useReducer(reducer: (state: any, action: any) => any, initial: any): [any, (action: any) => void];
declare function useContext(ctx: any): any;
declare function createContext(value?: any): any;
declare const Fragment: any;
/** The room's fake backend: 300 to 900 ms latency, fails about 1 call in 10. */
declare const api: { get(path: string): Promise<any>; post(path: string, body?: any): Promise<any> };
declare namespace JSX { interface IntrinsicElements { [name: string]: any } }

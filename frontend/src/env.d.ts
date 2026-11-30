/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** API origin, e.g. https://lakewatch.example.org/api. Default: /api (proxied to the API by Vite). */
  readonly VITE_API_URL?: string;
  /** Where the Swagger UI lives. Default: http://127.0.0.1:8000/docs */
  readonly VITE_API_DOCS_URL?: string;
  /** Optional MapLibre style URL for a basemap. Check its licence before publishing. */
  readonly VITE_BASEMAP_STYLE?: string;
}
interface ImportMeta { readonly env: ImportMetaEnv; }

declare module "*.vue" {
  import type { DefineComponent } from "vue";
  const component: DefineComponent<object, object, unknown>;
  export default component;
}

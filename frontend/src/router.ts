import { createRouter, createWebHistory } from "vue-router";
import HomeView from "./views/HomeView.vue";

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: "/", name: "home", component: HomeView, meta: { title: "LakeWatch Bengaluru" } },
    { path: "/atlas", name: "atlas", component: () => import("./views/AtlasView.vue"), meta: { title: "Atlas · LakeWatch" } },
    { path: "/ledger", name: "ledger", component: () => import("./views/LedgerView.vue"), meta: { title: "Ledger · LakeWatch" } },
    { path: "/insights", name: "insights", component: () => import("./views/InsightsView.vue"), meta: { title: "Insights · LakeWatch" } },
    { path: "/method", name: "method", component: () => import("./views/MethodView.vue"), meta: { title: "Method · LakeWatch" } },
    { path: "/:pathMatch(.*)*", name: "404", component: () => import("./views/NotFound.vue"), meta: { title: "Not found · LakeWatch" } },
  ],
  // scrolling is reset by the page transition, while the curtain hides the page
  scrollBehavior: () => false,
});

router.afterEach((to) => { document.title = (to.meta.title as string) || "LakeWatch Bengaluru"; });

import { defineConfig } from "vite";

// SITE_BASE is the path the host serves the site under; SITE_URL is the absolute production address for og:image and
// canonical (proposed, not reserved: see deployment/DEPLOYMENT_HANDOFF.md). Both are set at build time.
const siteUrl = (process.env.SITE_URL ?? "https://fraudguess-detector-study.pages.dev/").replace(/\/?$/, "/");

export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [
    { name: "private-crawl-policy", generateBundle() { this.emitFile({type: "asset", fileName: "robots.txt", source: "User-agent: *\nDisallow: /\n"}); } },
    { name: "site-url", transformIndexHtml: (html) => html.replaceAll("__SITE_URL__", siteUrl) },
    {
      // the two latin faces the first screen paints with, preloaded so the headline does not wait for the stylesheet
      name: "font-preload",
      transformIndexHtml(html, ctx) {
        const fonts = Object.keys(ctx.bundle ?? {}).filter((f) => /(figtree|fraunces)-latin-wght-normal-.*\.woff2$/.test(f));
        const links = fonts.map((f) => `<link rel="preload" href="./${f}" as="font" type="font/woff2" crossorigin>`).join("\n");
        return html.replace("<meta charset=\"utf-8\">", `<meta charset="utf-8">\n${links}`);
      },
    },
    {
      // the kit's motion.css stays a plain file but must follow the bundled system.css, as the kit orders them
      name: "motion-after-system",
      transformIndexHtml: {
        order: "post",
        handler(html) {
          const link = /\s*<link rel="stylesheet" href="[^"]*assets\/motion\/motion\.css">/;
          const m = html.match(link);
          return m ? html.replace(link, "").replace("</head>", `${m[0].trim()}\n</head>`) : html;
        },
      },
    },
  ],
  build: { outDir: "dist", emptyOutDir: true, assetsDir: "bundle", assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});

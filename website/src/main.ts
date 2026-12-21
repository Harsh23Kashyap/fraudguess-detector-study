// system.css and layout.css, unchanged in public/assets, go through the build so the first screen waits on one minified file;
// motion.css stays a plain link, where the kit checks for it.
import "../public/assets/system.css";
import "../public/assets/layout/layout.css";
import "@fontsource-variable/fraunces";
import "@fontsource-variable/figtree";
import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { fillIcons } from "./icons";
import { renderFlip, renderLedgers, renderMicrocluster, renderMinis, renderPrimaryChart } from "./figures";
import { mountBench } from "./bench";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

fillIcons(document);

function render(data: StudyData): void {
  renderLedgers(data);
  renderMicrocluster(data);
  renderFlip(data);
  renderPrimaryChart(data);
  renderMinis(data);
  mountBench(data, app, document.querySelector<HTMLElement>("#bench-evidence")!);
}

async function start(): Promise<void> {
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
    status.hidden = true;
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
    const flip = document.querySelector<HTMLElement>("#flip-readout");
    if (flip) flip.textContent = "The saved results could not be loaded, so the chart is empty. Use Retry in the case bench below.";
  }
}

// The saved results load once the hero has entered and painted, so the first screen never waits on them (at most 1.9 s).
function afterHero(): Promise<void> {
  const hero = document.querySelector<HTMLElement>(".hero[data-enter]");
  if (!hero || matchMedia("(prefers-reduced-motion: reduce)").matches || hero.classList.contains("is-entered")) return Promise.resolve();
  return new Promise((done) => {
    const timer = window.setTimeout(finish, 1500);
    const watch = new MutationObserver(() => { if (hero.classList.contains("is-entered")) finish(); });
    function finish(): void { window.clearTimeout(timer); watch.disconnect(); window.setTimeout(done, 400); }
    watch.observe(hero, { attributes: true, attributeFilter: ["class"] });
  });
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void afterHero().then(start);

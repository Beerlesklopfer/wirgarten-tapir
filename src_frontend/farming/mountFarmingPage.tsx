import type { ComponentType } from "react";
import { createRoot } from "react-dom/client";

export interface FarmingPageProps {
  csrfToken: string;
}

/** Mounts a page of the farming app into the root element of farming/base_farming.html. */
export function mountFarmingPage(Page: ComponentType<FarmingPageProps>) {
  const container = document.getElementById("farming-root");
  if (!container) {
    return;
  }
  const csrfToken = container.getAttribute("data-csrf-token") || "";
  createRoot(container).render(<Page csrfToken={csrfToken} />);
}

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

const root = document.getElementById("root");
if (root === null) {
  throw new Error("#root öğesi bulunamadı");
}

createRoot(root).render(
  <StrictMode>
    <h1>ServisFlow</h1>
  </StrictMode>,
);

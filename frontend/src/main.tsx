import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "./styles/tokens.css";
import "./styles/global.css";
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

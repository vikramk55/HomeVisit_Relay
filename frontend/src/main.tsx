import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./ui/ui.css";
import "./styles.css";

const root = document.getElementById("root");
if (!root) throw new Error("Missing application root.");
createRoot(root).render(<App/>);

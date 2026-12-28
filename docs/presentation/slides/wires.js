// Draw arrows between cards after layout.  wire(fromId, toId, {from:"r|l|t|b", to:"...", dash, color, label, curve})
const NS = "http://www.w3.org/2000/svg";
function anchor(el, side) {
  const r = el.getBoundingClientRect();
  return {
    r: [r.right, r.top + r.height / 2], l: [r.left, r.top + r.height / 2],
    t: [r.left + r.width / 2, r.top], b: [r.left + r.width / 2, r.bottom],
  }[side];
}
function wire(a, b, o = {}) {
  const svg = document.querySelector("svg.wires");
  const [x1, y1] = anchor(document.getElementById(a), o.from || "r");
  const [x2, y2] = anchor(document.getElementById(b), o.to || "l");
  const id = "m" + Math.random().toString(36).slice(2);
  const color = o.color || "rgba(255,255,255,.55)";
  svg.insertAdjacentHTML("beforeend",
    `<defs><marker id="${id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
       <path d="M0,0 L10,5 L0,10 z" fill="${color}"/></marker></defs>`);
  const p = document.createElementNS(NS, "path");
  const gap = o.gap ?? 6;
  let d;
  if (o.curve) {  // arc above (negative) or below
    const mx = (x1 + x2) / 2, my = Math.min(y1, y2) + o.curve;
    d = `M${x1},${y1 - gap} Q${mx},${my} ${x2},${y2 - gap}`;
  } else if (o.from === "b" && o.to === "t") {
    d = `M${x1},${y1 + gap} C${x1},${(y1 + y2) / 2} ${x2},${(y1 + y2) / 2} ${x2},${y2 - gap}`;
  } else if (o.from === "t" && o.to === "b") {
    d = `M${x1},${y1 - gap} C${x1},${(y1 + y2) / 2} ${x2},${(y1 + y2) / 2} ${x2},${y2 + gap}`;
  } else {
    d = `M${x1 + gap},${y1} L${x2 - gap - 4},${y2}`;
  }
  p.setAttribute("d", d);
  p.setAttribute("fill", "none");
  p.setAttribute("stroke", color);
  p.setAttribute("stroke-width", o.width || 2.4);
  if (o.dash) p.setAttribute("stroke-dasharray", "7 7");
  p.setAttribute("marker-end", `url(#${id})`);
  svg.appendChild(p);
  if (o.label) {
    const t = document.createElementNS(NS, "text");
    const lx = o.lx ?? (x1 + x2) / 2, ly = o.ly ?? ((o.curve ? Math.min(y1, y2) + o.curve / 2 : (y1 + y2) / 2) - 12);
    t.setAttribute("x", lx); t.setAttribute("y", ly); t.setAttribute("text-anchor", "middle");
    t.setAttribute("fill", o.labelColor || color); t.setAttribute("font-family", "Inter, Segoe UI"); t.setAttribute("font-size", o.labelSize || 17);
    t.setAttribute("font-weight", "500");
    t.textContent = o.label;
    svg.appendChild(t);
  }
}

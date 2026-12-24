"use client";
import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";

// Gráfico de preço: desenha com a largura real da tela, sem encolher o texto.
export default function Escada({ precos, atual }) {
  const ref = useRef(null);
  const [w, setW] = useState(560);
  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setW(e.contentRect.width));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);

  const n = Math.min(precos.length, Math.max(5, Math.floor(w / 58)));
  const ini = Math.max(0, Math.min(atual - 2, precos.length - n));
  const vistos = precos.slice(ini, ini + n);
  const x = (i) => 28 + (i * (w - 56)) / (n - 1);
  const y = (p) => 82 - (50 * (p - vistos[0])) / (vistos[n - 1] - vistos[0]);
  const linha = (ate) => vistos.slice(0, ate).map((p, i) => `${i ? "L" : "M"}${x(i)} ${y(p)}`).join(" ");
  const ja = atual - ini;

  return (
    <div ref={ref} className="mx-auto mt-6 w-full" style={{ maxWidth: 620 }}>
      <svg width={w} height="112" role="img" aria-label={`Preços: ${precos.map((p) => `R$${p}`).join(", ")}. Agora R$${precos[atual]}.`}>
        <path d={linha(n)} fill="none" stroke="var(--color-line-2)" strokeWidth="2" strokeLinecap="round" strokeDasharray="1 7" />
        <motion.path key={w} d={linha(ja + 1)} fill="none" stroke="var(--color-brand)" strokeWidth="2.5" strokeLinecap="round" initial={{ pathLength: 0 }} whileInView={{ pathLength: 1 }} viewport={{ once: true }} transition={{ duration: 1.4, delay: 0.3 }} />
        {vistos.map((p, i) => (
          <motion.g key={p} initial={{ opacity: 0, y: 10 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: 0.3 + i * 0.16 }}>
            {i === ja && <motion.circle cx={x(i)} cy={y(p)} r="6" fill="var(--color-brand)" animate={{ r: [6, 16], opacity: [0.6, 0] }} transition={{ duration: 1.6, repeat: Infinity }} />}
            <circle cx={x(i)} cy={y(p)} r={i === ja ? 6 : 4} fill={i <= ja ? "var(--color-brand)" : "var(--color-bg)"} stroke={i <= ja ? "var(--color-brand)" : "var(--color-ink-3)"} strokeWidth="1.5" />
            <text x={x(i)} y={y(p) - 13} textAnchor="middle" fontSize={i === ja ? 15 : 13} fontWeight={i === ja ? 600 : 500} fill={i === ja ? "var(--color-ink)" : "var(--color-ink-3)"}>R${p}</text>
            <text x={x(i)} y="106" textAnchor="middle" fontSize="11" fill={i === ja ? "var(--color-brand-ink)" : "var(--color-ink-3)"}>{i < ja ? "esgotou" : i === ja ? "agora" : i === ja + 1 ? "próximo" : ""}</text>
          </motion.g>
        ))}
      </svg>
    </div>
  );
}

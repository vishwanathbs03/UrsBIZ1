"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useLanguage } from "@/context/language-context";

const daysEn = ["Mon 14", "Tue 15", "Wed 16", "Thu 17", "Fri 18", "Sat 19", "Sun 20"];
const daysKn = ["ಸೋಮ 14", "ಮಂಗಳ 15", "ಬುಧ 16", "ಗುರು 17", "ಶುಕ್ರ 18", "ಶನಿ 19", "ಭಾನು 20"];
const examples = [
  { label: "No payment", kn: "ಪಾವತಿ ಇಲ್ಲ", day: -1, amount: 0 },
  { label: "₹10,000 on Thu", kn: "ಗುರು ₹10,000", day: 3, amount: 10000 },
  { label: "₹24,000 on Thu", kn: "ಗುರು ₹24,000", day: 3, amount: 24000 },
  { label: "₹24,000 on Sat", kn: "ಶನಿ ₹24,000", day: 5, amount: 24000 },
];
const inr = (value: number) => (value < 0 ? "−₹" : "₹") + Math.abs(value).toLocaleString("en-IN");

/** Standalone example using only synthetic, whole-rupee values from the execution kit. */
export function ExampleCashWeek() {
  const kn = useLanguage().language === "kn";
  const [selected, setSelected] = useState(0);
  const example = examples[selected];
  const days = kn ? daysKn : daysEn;
  const closes = days.map((_, i) => 48000 - (i >= 2 ? 45000 : 0) - (i >= 4 ? 25000 : 0) +
    (i >= example.day ? example.amount : 0));
  return (
    <details className="mt-3 rounded-xl border border-border p-3 text-xs" lang={kn ? "kn" : "en"}>
      <summary className="cursor-pointer font-semibold text-primary">
        {kn ? "ಉದಾಹರಣೆ ವಾರ ಪ್ರಯತ್ನಿಸಿ" : "Try an example week"}
      </summary>
      <div className="mt-3 space-y-3" data-testid="example-cash-week">
        <p className="font-medium">
          {kn ? "ಮಾದರಿ ಮಾತ್ರ · 14–20 ಡಿಸೆಂಬರ್ 2026 · ಏನನ್ನೂ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ" : "Sample only · 14–20 December 2026 · Nothing is saved"}
        </p>
        <p>
          {kn
            ? "₹48,000 ರಿಂದ ಪ್ರಾರಂಭಿಸಿ. ಬುಧವಾರ ₹45,000 ಪೂರೈಕೆದಾರ ಬಿಲ್ ಮತ್ತು ಶುಕ್ರವಾರ ₹25,000 ವೇತನ ಪಾವತಿ ಇದೆ. ಗ್ರಾಹಕ ಯಾವಾಗ ಪಾವತಿಸುತ್ತಾರೆ?"
            : "Start with ₹48,000. A supplier bill of ₹45,000 falls due on Wednesday and payroll of ₹25,000 on Friday. When does the customer pay?"}
        </p>
        <div className="flex flex-wrap gap-2">{examples.map((item, i) =>
          <Button type="button" key={item.label} size="sm" aria-pressed={i === selected}
            variant={i === selected ? "default" : "outline"} onClick={() => setSelected(i)}>{kn ? item.kn : item.label}</Button>
        )}</div>
        <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4 xl:grid-cols-7">
          {days.map((day, i) => <div key={day} className="rounded-lg bg-secondary/50 p-2">
            <dt className="text-muted-foreground">{day}</dt>
            <dd className={closes[i] < 0 ? "font-bold text-rose-700 dark:text-rose-300" : "font-semibold"}>{inr(closes[i])}</dd>
          </div>)}
        </dl>
        <p aria-live="polite" className="font-medium">
          {closes[4] < 0
            ? (kn ? "ಶುಕ್ರವಾರದ ಕೊರತೆ " : "Friday shortfall ") + inr(-closes[4])
            : (kn ? "ಶುಕ್ರವಾರದ ಹೆಚ್ಚುವರಿ " : "Friday surplus ") + inr(closes[4])}.
          {" "}{kn ? "ಮಾದರಿ ವಾರದ ನಂತರ ಬಾಕಿ ಬಿಲ್ " : "Invoice still open after the example week "}{inr(24000 - example.amount)}.
          {example.day === 5 && (kn ? " ಶನಿವಾರದ ಪಾವತಿ ಶುಕ್ರವಾರದ ವೇತನಕ್ಕೆ ತಡವಾಗುತ್ತದೆ." : " A Saturday payment arrives too late for Friday payroll.")}
        </p>
      </div>
    </details>
  );
}

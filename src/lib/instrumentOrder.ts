import type { Instrument } from "@/lib/types/market";

/** Put account-bound symbols first, then user order, then the rest. */
export function prioritizeInstruments(
  instruments: Instrument[],
  prioritySymbols: string[],
  userOrder: string[] = [],
): Instrument[] {
  const bySym = Object.fromEntries(instruments.map((i) => [i.symbol.toUpperCase(), i]));
  const priorityUpper = prioritySymbols.map((s) => s.toUpperCase());
  const prioritySet = new Set(priorityUpper);

  const result: Instrument[] = [];
  const seen = new Set<string>();

  for (const sym of priorityUpper) {
    const inst = bySym[sym];
    if (inst && !seen.has(inst.symbol)) {
      result.push(inst);
      seen.add(inst.symbol);
    }
  }

  for (const sym of userOrder) {
    const inst = bySym[sym.toUpperCase()];
    if (inst && !seen.has(inst.symbol)) {
      result.push(inst);
      seen.add(inst.symbol);
    }
  }

  for (const inst of instruments) {
    if (!seen.has(inst.symbol) && !prioritySet.has(inst.symbol.toUpperCase())) {
      result.push(inst);
      seen.add(inst.symbol);
    }
  }

  return result;
}

/** Localized strategy names and descriptions keyed by strategy `name` from the API. */

export function strategyDisplayName(name: string, t: (key: string) => string): string {
  const key = `strategyCatalog.${name}.name`;
  const translated = t(key);
  return translated === key ? name : translated;
}

export function strategyDisplayDescription(
  name: string,
  fallback: string,
  t: (key: string) => string,
): string {
  const key = `strategyCatalog.${name}.description`;
  const translated = t(key);
  return translated === key ? fallback : translated;
}

export function strategyParamLabel(
  strategyName: string,
  paramKey: string,
  t: (key: string) => string,
): string {
  const key = `strategyCatalog.${strategyName}.params.${paramKey}`;
  const translated = t(key);
  return translated === key ? paramKey : translated;
}
